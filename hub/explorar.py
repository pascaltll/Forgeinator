"""v3.65 · Explorar y buscar en JSON, sin interfaz ni red, para Forge dentro de Steam (QAM Rail).
`python3 -m hub.explorar cats` · `python3 -m hub.explorar list <consola|Todos> <desde> [búsqueda…]`."""
import json
import sys

from . import agrupar, catalog, gamedict, install

PAGE = 60


def visible(e: dict, installed: bool) -> bool:
    """Como Explorar de la app: lo que es «solo código» no estorba, salvo que ya esté instalado."""
    return installed or "solo-codigo" not in (e.get("tags") or [])


def _groups(entries: list, info, project: dict) -> list:
    """Un juego = sus proyectos visibles, con el que lo representa primero."""
    seen = [e for e in entries if visible(e, bool(info(e)["installed"]))]
    return [agrupar.order(m, project, info) for m in agrupar.group(seen, project)]


def _name(members: list, project: dict) -> str:
    return (agrupar.title(members[0], project) if len(members) > 1 else str(members[0].get("name") or ""))[:120]


def _item(e: dict, i: dict) -> dict:
    on = bool(i["installed"])
    return {"id": e["id"], "name": str(e.get("name") or "")[:120], "platform": e.get("platform") or "", "repo": e.get("repo") or "",
            "notes": str(e.get("notes") or "")[:300], "installed": on, "lid": (i.get("launcher_id") or "") if on else "",
            "version": str(i.get("version") or "")[:40] if on else ""}


def _platform(members: list, project: dict) -> str:
    return next(filter(None, (agrupar.console(e, project) for e in members)), members[0].get("platform") or "")


def cats(entries: list, info, project: dict = None) -> dict:
    """Puro (probado): consolas con su recuento de juegos. `info(e)` = {installed, …}."""
    count, inst, groups = {}, 0, _groups(entries, info, project or {})
    for m in groups:
        inst += any(info(e)["installed"] for e in m)
        if _platform(m, project or {}):
            count[_platform(m, project or {})] = count.get(_platform(m, project or {}), 0) + 1
    return {"ok": True, "total": len(groups), "installed": inst,
            "platforms": [{"name": p, "n": n} for p, n in sorted(count.items(), key=lambda kv: (-kv[1], kv[0]))]}


def listing(entries: list, info, platform: str = "Todos", offset: int = 0, query: str = "", project: dict = None) -> dict:
    """Puro (probado): una página de juegos, los instalados primero y luego por nombre. `ports` lleva los proyectos si hay varios."""
    project, hits = project or {}, []
    for m in _groups(entries, info, project):
        on = any(info(e)["installed"] for e in m)
        if platform == "Instalados" and not on or platform not in ("Todos", "Instalados") and _platform(m, project or {}) != platform:
            continue
        if query and not any(gamedict.match(e, query) for e in m):
            continue
        hits.append((not on, _name(m, project).lower(), m))
    hits.sort(key=lambda h: h[:2])
    items = []
    for _off, _n, m in hits[offset:offset + PAGE]:
        it = _item(m[0], info(m[0]))
        it["name"], it["platform"] = _name(m, project), _platform(m, project)
        it["ports"] = [{**_item(e, info(e)), "port": agrupar.label(e, project)[:60], "about": agrupar.about(e, project)}
                       for e in m[:30]] if len(m) > 1 else []
        items.append(it)
    return {"ok": True, "total": len(hits), "offset": offset, "items": items}


def ports(entries: list, info, eid: str, project: dict) -> dict:
    """Los proyectos de un juego, repartidos en apartados. Consulta GitHub para saber qué descargas traen."""
    members = next((m for m in _groups(entries, info, project) if any(e["id"] == eid for e in m)), None)
    if not members:
        return {"ok": False, "error": "juego no encontrado"}
    got = agrupar.check(members)
    members, copies = agrupar.unique(members, project, info, agrupar.cached)      # después de mirar: la caché ya dice si se mudó

    def item(e):
        kind = {"linux": "Linux", "windows": "Windows (Proton)", "none": "sin descarga para PC"}.get(got.get(e["id"]), "")
        about = " · ".join(filter(None, [agrupar.about({**e, "tags": []}, project), kind]))
        return {**_item(e, info(e)), "port": agrupar.label(e, project)[:60], "about": about}
    return {"ok": True, "name": _name(members, project),
            "sections": [{"key": k, "items": [item(e) for e in v[:30]]} for k, v in agrupar.sections(members, project, info, lambda e: got.get(e["id"]), agrupar.marks(), copies)]}


def move(entries: list, eid: str, where: str) -> dict:
    """Manda un proyecto a «otros» o lo devuelve al juego («juego»). Se guarda por repositorio."""
    e = next((x for x in entries if x["id"] == eid), None)
    if not e or not e.get("repo") or where not in ("otros", "juego"):
        return {"ok": False, "error": "no puedo mover ese proyecto"}
    agrupar.mark(e["repo"], where)
    return {"ok": True}


def main(args: list) -> dict:
    entries = catalog.load()
    if args[:1] == ["mark"] and len(args) == 3:
        return move(entries, args[1], args[2])
    games = install.launcher_games()
    index = install.build_index(games, entries)

    def info(e):
        return install.installed_info(e, games, entries, index)
    if args[:1] == ["cats"]:
        return cats(entries, info, agrupar.load_info())
    if args[:1] == ["list"] and len(args) >= 3 and args[2].isdigit():
        return listing(entries, info, args[1], int(args[2]), " ".join(args[3:])[:80], agrupar.load_info())
    if args[:1] == ["ports"] and len(args) == 2:
        return ports(entries, info, args[1], agrupar.load_info())
    return {"ok": False, "error": "orden no válida"}


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1:]), ensure_ascii=False))
