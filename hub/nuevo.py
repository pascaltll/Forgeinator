"""v3.66 · Instalar un juego NUEVO sin interfaz (para Forge dentro de Steam). Solo el caso común: build de Linux y, si el port
lo pide, una copia tuya sin comprimir. Lo demás se dice por qué y se hace en la app.
`python3 -m hub.nuevo plan <id> [versión]` · `copias <id>` · `usar <id> <archivo> [igual]`."""
import json
import shutil
import sys
from pathlib import Path

from . import catalog, config, copias, directplay, estado, formats, github, install, library, qamlink, roms, versiones


def need_of(e: dict) -> dict:
    """¿Pide una copia tuya? Como en la ficha de la app: si dice qué archivo, o si es de una consola."""
    req = e.get("requires") or {}
    needed = bool(roms.req_lines(req)) or str(e.get("platform") or "").strip().lower() not in ("", "pc")
    serials = [] if req.get("any_serial") else (req.get("serials") or [])
    return {"needed": needed, "discs": len(serials) if len(serials) >= 2 else 1, "line": copias.need_line(req) if needed else ""}


def why_app(e: dict, rel: dict, need: dict) -> str:
    """'' si Steam puede instalarlo; si no, por qué hay que ir a la app. Puro (probado)."""
    if not e.get("repo"):
        return "no tiene repositorio con descargas"
    if need["discs"] > 1:
        return "pide varios discos"
    assets = rel.get("assets") or []
    if not rel.get("tag"):
        return rel.get("error") or "todavía no publica versiones"
    if not assets or (assets[0].get("class") or {}).get("os") != "linux":
        return "solo trae versión de Windows" if rel.get("win_assets") else "no publica un build para Linux"
    return ""


def linked_copy(e: dict) -> str:
    lk = library.link_get(e["id"])
    return str(lk) if lk and Path(lk).is_file() and not copias.problem(lk, e.get("requires") or {}) else ""


def busy_folder(e: dict) -> bool:
    """La carpeta donde iría ya tiene cosas: no se instala encima sin mirar."""
    d = install.target_dir(e)
    return d.is_dir() and any(d.iterdir())


def facts(eid: str, tag: str = "") -> dict:
    """Todo lo que hay que saber de un juego sin instalar (lee el disco y, si la caché es vieja, consulta GitHub)."""
    entries = catalog.load()
    e = next((x for x in entries if x["id"] == eid), None)
    if not e:
        return {"entry": None}
    inf = install.installed_info(e, None, entries)
    rel = github.latest(versiones.cached_name(e["repo"]), config.settings().get("arch", "x86_64"),
                        filt=e.get("asset_filter", ""), tag=tag) if e.get("repo") else {}
    return {"entry": e, "inf": inf, "rel": rel, "need": need_of(e), "copy": linked_copy(e), "occupied": not inf["installed"] and busy_folder(e)}


def refusal(f: dict, tag: str) -> str:
    """'' si se puede instalar ya. Puro (probado)."""
    if not f.get("entry"):
        return "no conozco ese juego"
    if f["inf"].get("installed"):
        return "ya está instalado"
    why = why_app(f["entry"], f.get("rel") or {}, f["need"])
    if why:
        return why + ": instálalo en Forgeinator"
    if f["rel"].get("tag") != tag:
        return f"la versión {tag} no está en la lista de GitHub"
    if f["need"]["needed"] and not f.get("copy"):
        return "falta elegir tu copia del juego"
    if f.get("occupied"):
        return "la carpeta del juego ya tiene archivos: revísala en Forgeinator"
    return ""


def choices(summary: list, limit: int = 10) -> list:
    """Las versiones que se pueden instalar desde Steam: las que traen build de Linux. Puro (probado)."""
    return [{"tag": r["tag"], "date": str(r.get("published") or "")[:10], "prerelease": bool(r.get("prerelease"))} for r in summary if r.get("linux")][:limit]


def plan(eid: str, tag: str = "") -> dict:
    """Lo que enseña la ficha de Steam. `tag`: otra versión que la recomendada."""
    f = facts(eid, tag)
    e = f.get("entry")
    if not e:
        return {"ok": False, "error": "no conozco ese juego"}
    rel, need = f.get("rel") or {}, f["need"]
    assets = rel.get("assets") or []
    size = int(assets[0].get("size") or 0) if assets else 0
    hit = github.from_cache(versiones.cached_name(e["repo"]), config.DEFAULT_SETTINGS["arch"]) if e.get("repo") else None
    root = config.GAMES_DIR if config.GAMES_DIR.is_dir() else Path.home()
    return {"ok": True, "name": str(e.get("name") or "")[:120], "platform": e.get("platform") or "", "repo": e.get("repo") or "",
            "installed": bool(f["inf"]["installed"]), "why_app": why_app(e, rel, need), "occupied": f["occupied"],
            "need": need["needed"], "need_line": need["line"], "copy": f["copy"], "copy_name": Path(f["copy"]).name if f["copy"] else "",
            "tag": rel.get("tag") or "", "size": size, "versions": choices(hit[1]) if hit else [],
            "lid": str(f["inf"].get("launcher_id") or "") if f["inf"]["installed"] else "", "free": shutil.disk_usage(root).free}


def found(eid: str) -> dict:
    """Tus archivos que pueden ser este juego, cada uno con su veredicto."""
    e = next((x for x in catalog.load() if x["id"] == eid), None)
    if not e:
        return {"ok": False, "error": "no conozco ese juego"}
    cfg = config.settings()
    index = roms.load_index() or roms.scan(roms.roots(cfg))
    extra = list(cfg.get("watch_dirs") or []) + [config.DATA / "downloads"]
    rows = []
    for v, why, path in copias.collect(e, index, extra):
        try:
            size = Path(path).stat().st_size
        except OSError:
            continue
        if formats.kind(path) != "plain":
            v, why = "no", "comprimido: prepáralo en Forgeinator"
        rows.append({"v": v, "why": why, "path": str(path), "name": Path(path).name, "size": size})
    return {"ok": True, "need_line": need_of(e)["line"], "rows": rows}


def use(eid: str, path: str, anyway: bool = False) -> dict:
    """Comprueba un archivo y lo deja enlazado como tu copia de ese juego. No mueve ni copia nada: enlaza."""
    e = next((x for x in catalog.load() if x["id"] == eid), None)
    if not e:
        return {"ok": False, "error": "no conozco ese juego"}
    p = Path(path)
    if not p.is_file():
        return {"ok": False, "error": "ese archivo ya no está"}
    if formats.kind(p) != "plain":
        return {"ok": False, "error": "está comprimido: prepáralo en Forgeinator"}
    v, why = copias.verdict(p, e.get("requires") or {})
    if v == "no":
        estado.note_file(e["id"], p, False, why)
        return {"ok": False, "error": why}
    if v == "duda" and not anyway:
        return {"ok": False, "error": "no se puede comprobar", "ask": True}
    library.link_set(e["id"], p)
    library.adopt(p, e.get("platform") or "otros", "link")
    estado.note_file(e["id"], p, True, why if v == "si" else "elegido manualmente")
    return {"ok": True, "name": p.name, "placed": _place(e, p)}


def _place(e: dict, p: Path) -> bool:
    """Si ya está instalado, lo pone donde el juego lo busca, como la app. Un fallo aquí no deshace el enlace."""
    try:
        inf = install.installed_info(e, install.launcher_games(), catalog.load())
        if not inf["installed"]:
            return False
        done = [library.place(e, p, inf["dir"]), library.place_rom(e, p)]
        if config.settings().get("link_in_project", True):
            done.append(library.place_default(e, p, inf["dir"]))
        return any(done)
    except (OSError, ValueError, KeyError) as ex:
        print(f"[forge] «{e['id']}»: enlazado, pero no se pudo colocar ({ex})", file=sys.stderr, flush=True)
        return False


def mine(lid: str) -> dict:
    """De un juego ya instalado: su ficha de catálogo, si pide copia y cuál tiene enlazada."""
    entries, games = catalog.load(), install.launcher_games()
    hits = [e for e in entries if e["id"] == lid] + [e for e in entries if e["id"] != lid]
    for e in hits:
        inf = install.installed_info(e, games, entries)
        if inf["installed"] and inf.get("launcher_id") == lid:
            need, lk = need_of(e), library.link_get(e["id"])
            return {"ok": True, "id": e["id"], "need": need["needed"], "need_line": need["line"],
                    "copy_name": Path(lk).name if lk and Path(lk).is_file() else ""}
    return {"ok": False, "error": "no encuentro la ficha de ese juego"}


def to_steam(e: dict, lid: str) -> str:
    """Acceso de Steam con su arte, por QAM Rail (sin reiniciar Steam). '' si fue bien; si no, el motivo."""
    try:
        exe = directplay.ensure_script(lid, config.settings().get("direct_play", True))
        art = {}
        folder = Path(install.installed_info(e)["dir"]) / "art"
        for f in folder.iterdir() if folder.is_dir() else []:
            if f.stem.lower() in qamlink.ART_KEYS:
                art[f.stem.lower()] = f
        if "portrait" not in art:                       # al menos la carátula que Forgeinator ya tiene bajada
            cover = next(iter((config.DATA / "covers").glob(e["id"] + ".*")), None)
            if cover:
                art["portrait"] = cover
        r = qamlink.add_all([(lid, qamlink.game_request(lid, e["name"], str(exe), art=art, appid=qamlink.known_appids(config.DATA).get(lid)))])
        if not r["ok"]:
            return r["error"]
        if r["failed"]:
            return r["failed"][0][1]
        qamlink.remember_appid(config.DATA, lid, r["appids"][lid])
        return ""
    except (OSError, KeyError, ValueError) as ex:
        return str(ex)


def main(args: list) -> dict:
    if args[:1] == ["plan"] and len(args) in (2, 3):
        return plan(*args[1:])
    if args[:1] == ["mio"] and len(args) == 2:
        return mine(args[1])
    if args[:1] == ["copias"] and len(args) == 2:
        return found(args[1])
    if args[:1] == ["usar"] and len(args) in (3, 4):
        return use(args[1], args[2], args[3:] == ["igual"])
    return {"ok": False, "error": "orden no válida"}


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1:]), ensure_ascii=False))
