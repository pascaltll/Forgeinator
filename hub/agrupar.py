"""Un juego, varios proyectos (v3.68): junta las tarjetas del mismo juego para enseñarlas como una sola.
Solo agrupa lo que se ve: no cambia ids, carpetas ni el catálogo. Los datos de cada proyecto (estrellas, versión…) salen de
awesome-decomp-games, guardados aparte en project-info.json para todos los repositorios, estén en la lista que estén."""
import json
import re

from . import config, gamedict
from .catalog import is_host

FILE = config.DATA / "project-info.json"
FIELDS = ("platform", "title", "game_key", "stars", "release", "release_date", "archived")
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


def base_name(name) -> str:
    """«Juego (nombre del port)» → «Juego». Admite paréntesis anidados y varios seguidos."""
    s = str(name or "").strip()
    while s.endswith(")"):
        depth, i = 0, len(s) - 1
        while i >= 0:
            depth += {")": 1, "(": -1}.get(s[i], 0)
            if depth == 0:
                break
            i -= 1
        if i <= 0:
            break
        s = s[:i].rstrip()
    return s


def port_name(name, repo) -> str:
    full = str(name or "").strip()
    base = base_name(full)
    return full[len(base):].strip()[1:-1] if full != base else str(repo or base)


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
