"""Un juego, varios proyectos (v3.68): junta las tarjetas del mismo juego para enseñarlas como una sola.
Solo agrupa lo que se ve: no cambia ids, carpetas ni el catálogo. Los datos de cada proyecto (estrellas, versión…) salen de
awesome-decomp-games, guardados aparte en project-info.json para todos los repositorios, estén en la lista que estén."""
import json
import re
from concurrent.futures import ThreadPoolExecutor

from . import config, gamedict, github
from .catalog import is_host

FILE = config.DATA / "project-info.json"
MARKS = config.DATA / "grouping.local.json"        # lo que mueves tú; las actualizaciones no lo tocan
FIELDS = ("platform", "type", "title", "game_key", "stars", "release", "release_date", "archived")
_cache = {"stamp": None, "data": {}}


def save_info(data: dict, path=None) -> int:
    out = {}
    for g in data.get("games", []):
        repo = str(g.get("repo") or "").lower()
        if repo:
            d = {k: g[k] for k in FIELDS if g.get(k)}
            if "release_date" in d:
                d["date"] = d.pop("release_date")
            out[repo] = d
    path = path or FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)
    return len(out)


def load_info() -> dict:
    try:
        stamp = (str(FILE), FILE.stat().st_mtime_ns)
        if _cache["stamp"] != stamp:
            _cache.update(stamp=stamp, data=json.loads(FILE.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return {}
    return _cache["data"]


def _of(e, info) -> dict:
    return info.get(str(e.get("repo") or "").lower()) or {}


def _strip_last(s: str) -> tuple:
    """(sin el último paréntesis, lo de dentro) o (s, "") si no acaba en uno completo."""
    depth, i = 0, len(s) - 1
    while i >= 0 and s.endswith(")"):
        depth += {")": 1, "(": -1}.get(s[i], 0)
        if depth == 0:
            break
        i -= 1
    return (s[:i].rstrip(), s[i + 1:-1].strip()) if s.endswith(")") and i > 0 else (s, "")


def base_name(name) -> str:
    """«Juego (nombre del port)» → «Juego». Admite paréntesis anidados y varios seguidos."""
    s = str(name or "").strip()
    while True:
        shorter, inside = _strip_last(s)
        if shorter == s:
            return s
        s = shorter


def port_name(name, repo) -> str:
    """Lo del último paréntesis; sin paréntesis, el repositorio."""
    full = str(name or "").strip()
    return _strip_last(full)[1] or str(repo or full)


def title(e, info) -> str:
    return base_name(_of(e, info).get("title") or e.get("name"))


# Aparatos a los que se llevan ports. Sin otro dato, RecompLauncher los anota como «consola» del juego.
_TARGETS = ("Switch", "Nintendo Switch", "PS Vita", "Nintendo 3DS", "PlayStation 3")


_NEVER = ("switch2", "psvita", "ps5", "playstation5")          # ahí solo se llevan ports, los anote quien los anote


def console(e, info) -> str:
    """De qué consola es el juego: lo que diga awesome de ese repo; si no, la tarjeta. «» si solo se sabe dónde corre."""
    from .indexers import platform
    p = platform(_of(e, info).get("platform"))
    if not p or "/" in p:
        p = e.get("platform") or ""
        if p in _TARGETS:
            return ""
    if not p or is_host(p) or p.lower().replace(" ", "") in _NEVER:
        return ""
    return "Nintendo Switch" if p == "Switch" else p


def group(cards, info) -> list:
    """Puro (probado): lista de grupos, en el orden en que aparece cada uno. Dos consolas distintas nunca se juntan."""
    keys = []
    for n, e in enumerate(cards):
        names = {gamedict.norm(e.get("name") and base_name(e.get("name"))), gamedict.norm(title(e, info))}
        k = {("n", x) for x in names if x}
        if _of(e, info).get("game_key"):
            k.add(("k", _of(e, info)["game_key"]))
        keys.append(k or {("i", n)})
    consoles = {}
    for e, k in zip(cards, keys):
        if console(e, info):
            for x in k:
                consoles.setdefault(x, set()).add(console(e, info))
    parent = list(range(len(cards)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    have = [{console(e, info)} - {""} for e in cards]
    first = {}
    for i, (e, k) in enumerate(zip(cards, keys)):
        for x in sorted(k):
            c = console(e, info)
            if not c:                                  # sin consola: se une solo si ese nombre tiene una única consola
                known = consoles.get(x, set())
                if len(known) > 1:
                    c = "?"
                else:
                    c = next(iter(known), "")
            j = first.setdefault((x, c), i)
            a, b = root(i), root(j)
            if a != b and len(have[a] | have[b]) <= 1:
                parent[b] = a
                have[a] |= have[b]
    out = {}
    for i, e in enumerate(cards):
        out.setdefault(root(i), []).append(e)
    return list(out.values())


def order(members, info, state) -> list:
    """El que representa al juego va primero: instalado, con descarga, más estrellas."""
    def key(e):
        d = _of(e, info)
        linux = "linux" in (e.get("tags") or [])
        return (not state(e)["installed"], not (d.get("release") or linux), -int(d.get("stars") or 0), str(e.get("name") or "").lower())
    return sorted(members, key=key)


def label(e, info) -> str:
    """El nombre del port: el paréntesis del título de awesome (la tarjeta puede traer el de otra lista); si no, el repositorio."""
    return port_name(_of(e, info).get("title") or e.get("name"), e.get("repo"))


def about(e, info) -> str:
    d, bits = _of(e, info), []
    if d.get("stars"):
        bits.append(f"★ {d['stars']}")
    if d.get("release"):
        bits.append(str(d["release"])[:30] + (f" ({str(d['date'])[:7]})" if d.get("date") else ""))
    if "linux" in (e.get("tags") or []):
        bits.append("Linux")
    if d.get("archived"):
        bits.append("archivado")
    return " · ".join(bits)


# ── dentro de un juego (v3.69) ──
MAX_CHECK = 12                                       # consultas a GitHub por apertura (sin sesión hay 60 por hora)
_MOD = re.compile(r"\bmods?\b|rando|texture|hd pack|translation|\bpatch", re.I)
_DEVICE = re.compile(r"android|\bios\b|\bipa\b|switch|(\b|_)nx(\b|_)|vita|(\b|_)ps[45](\b|_)|3ds|anbernic|visionos|webgl|wasm", re.I)
_PC = re.compile(r"linux|windows|\bpc\b", re.I)


def download(e, fetch=False):
    """Qué descarga trae el proyecto: «linux», «windows», «none» o None (no se sabe). Con `fetch` puede consultar GitHub."""
    repo = e.get("repo") or ""
    if not repo:
        return "none"
    arch, filt = "x86_64", e.get("asset_filter", "")
    hit = github.from_cache(repo, arch, filt)
    if hit:
        rows = hit[1]
    elif fetch:
        r = github.releases(repo, timeout=8)
        if r["error"] and not r["releases"]:
            return "none" if "no encontrados" in r["error"] else None
        rows = github.summary(repo, arch, filt, r=r)
    else:
        return None
    return "linux" if any(x["linux"] for x in rows) else "windows" if any(x["windows"] for x in rows) else "none"


def check(members, fetch=True) -> dict:
    """{id: descarga}. Lo guardado no cuesta; como mucho MAX_CHECK proyectos sin guardar se consultan, de cuatro en cuatro."""
    out = {e["id"]: download(e) for e in members}
    todo = [e for e in members if out[e["id"]] is None][:MAX_CHECK] if fetch else []
    if todo:
        with ThreadPoolExecutor(4) as pool:
            out.update(zip((e["id"] for e in todo), pool.map(lambda e: download(e, fetch=True), todo)))
    return out


NEEDS = {"note": "Necesitas tu propia copia del juego; el proyecto no incluye sus archivos."}
_RECOMP = re.compile(r"recomp|decomp", re.I)


def fix_copy(e: dict, info: dict):
    """La ficha de RecompLauncher dice «PC» y nada más: la consola sale de awesome, y todo recomp o decomp pide tu copia."""
    d = _of(e, info)
    if is_host(e.get("platform")):
        c = console({**e, "platform": ""}, info)
        if c:
            e["platform"] = c
    if e.get("requires") or not is_host(e.get("platform")):
        return                                                  # con consola ya se pide copia
    if d.get("type") in ("static-recomp", "decompilation") or _RECOMP.search(" ".join([str(e.get("repo") or ""), str(e.get("notes") or "").split(" · ")[0]])):
        e["requires"] = dict(NEEDS)


def marks() -> dict:
    """{repositorio: «otros» | «juego»}."""
    try:
        d = json.loads(MARKS.read_text(encoding="utf-8"))
        return {str(k): v for k, v in d.items() if v in ("otros", "juego")}
    except (OSError, ValueError, AttributeError):
        return {}


def mark(repo: str, where: str):
    d = marks()
    d.pop(repo.lower(), None)
    if where:
        d[repo.lower()] = where
    MARKS.parent.mkdir(parents=True, exist_ok=True)
    tmp = MARKS.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, indent=1), encoding="utf-8")
    tmp.replace(MARKS)


def cached(e) -> tuple:
    """(última versión, repositorio actual) según lo guardado de GitHub; sin consultar nada."""
    repo = str(e.get("repo") or "")
    hit = github.from_cache(repo) if repo else None
    last = hit[0] if hit else {}
    parts = str(last.get("html_url") or "").split("/")
    now = "/".join(parts[3:5]) if len(parts) > 4 else repo
    return str(last.get("tag") or ""), now


def unique(members, info, state, seen) -> tuple:
    """Puro (probado): (proyectos sin los mudados, ids que son copia). `seen(e)` = lo que devuelve cached()."""
    best = sorted(members, key=lambda e: (not state(e)["installed"], not _of(e, info), -int(_of(e, info).get("stars") or 0)))
    repos, names, drop, copies = set(), set(), set(), set()
    for e in best:
        tag, now = seen(e)
        now = now.lower()
        if now and now in repos:                            # el mismo proyecto con su dirección vieja
            drop.add(e["id"])
            continue
        repos.add(now)
        name = gamedict.norm(label(e, info))
        if tag and name != gamedict.norm(e.get("repo")):    # sin paréntesis no hay nombre de port que comparar
            if (name, tag) in names and not state(e)["installed"]:
                copies.add(e["id"])
            names.add((name, tag))
    return [e for e in members if e["id"] not in drop], copies


def sections(members, info, state, got, moved=None, copies=()) -> list:
    """Puro (probado): [(apartado, proyectos)] sin apartados vacíos. `got(e)` = lo que devuelve download()."""
    def other(e):
        if state(e)["installed"]:
            return False
        where = (moved or {}).get(str(e.get("repo") or "").lower())
        if where:
            return where == "otros"
        if e["id"] in copies:
            return True
        text = " ".join([label(e, info), str(e.get("repo") or "").split("/")[-1], str(e.get("name") or "")])
        return got(e) == "none" or bool(_MOD.search(text)) or bool(_DEVICE.search(text) and got(e) != "linux" and not _PC.search(text))

    def key(e):
        return (not state(e)["installed"], {"linux": 0, "windows": 1}.get(got(e), 2), -int(_of(e, info).get("stars") or 0), label(e, info).lower())
    mine = sorted((e for e in members if not other(e)), key=key)
    best = mine[0] if mine and (state(mine[0])["installed"] or got(mine[0]) in ("linux", "windows")) else None
    rest = [e for e in mine if e is not best]
    out = [("recomendado", [best] if best else []), ("consola", [e for e in rest if got(e) in ("linux", "windows") or state(e)["installed"]]),
           ("sin", [e for e in rest if got(e) not in ("linux", "windows") and not state(e)["installed"]]),
           ("otros", sorted((e for e in members if other(e)), key=key))]
    return [(k, v) for k, v in out if v]
