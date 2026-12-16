"""v3.65 · Explorar y buscar en JSON, sin interfaz ni red, para Forge dentro de Steam (QAM Rail).
`python3 -m hub.explorar cats` · `python3 -m hub.explorar list <consola|Todos> <desde> [búsqueda…]`."""
import json
import sys

from . import catalog, gamedict, install

PAGE = 60


def visible(e: dict, installed: bool) -> bool:
    """Como Explorar de la app: lo que es «solo código» no estorba, salvo que ya esté instalado."""
    return installed or "solo-codigo" not in (e.get("tags") or [])


def cats(entries: list, info) -> dict:
    """Puro (probado): consolas con su recuento. `info(e)` = {installed, …}."""
    count, total, inst = {}, 0, 0
    for e in entries:
        on = bool(info(e)["installed"])
        if not visible(e, on):
            continue
        total, inst = total + 1, inst + on
        if e.get("platform"):
            count[e["platform"]] = count.get(e["platform"], 0) + 1
    return {"ok": True, "total": total, "installed": inst,
            "platforms": [{"name": p, "n": n} for p, n in sorted(count.items(), key=lambda kv: (-kv[1], kv[0]))]}


def listing(entries: list, info, platform: str = "Todos", offset: int = 0, query: str = "") -> dict:
    """Puro (probado): una página de juegos, los instalados primero y luego por nombre."""
    hits = []
    for e in entries:
        if platform not in ("Todos", "Instalados") and e.get("platform") != platform:
            continue
        if query and not gamedict.match(e, query):
            continue
        i = info(e)
        on = bool(i["installed"])
        if platform == "Instalados" and not on or not visible(e, on):
            continue
        hits.append((not on, str(e.get("name") or "").lower(), e, i))
    hits.sort(key=lambda h: h[:2])
    return {"ok": True, "total": len(hits), "offset": offset,
            "items": [{"id": e["id"], "name": str(e.get("name") or "")[:120], "platform": e.get("platform") or "", "repo": e.get("repo") or "",
                       "notes": str(e.get("notes") or "")[:300], "installed": not out, "lid": i.get("launcher_id") or "" if not out else "",
                       "version": str(i.get("version") or "")[:40] if not out else ""} for out, _n, e, i in hits[offset:offset + PAGE]]}


def main(args: list) -> dict:
    entries = catalog.load()
    games = install.launcher_games()
    index = install.build_index(games, entries)

    def info(e):
        return install.installed_info(e, games, entries, index)
    if args[:1] == ["cats"]:
        return cats(entries, info)
    if args[:1] == ["list"] and len(args) >= 3 and args[2].isdigit():
        return listing(entries, info, args[1], int(args[2]), " ".join(args[3:])[:80])
    return {"ok": False, "error": "orden no válida"}


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1:]), ensure_ascii=False))
