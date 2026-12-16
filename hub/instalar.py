"""v3.62 · Instalar una versión de un juego, sin interfaz: qué hay que hacer al pedirla y qué se hace al terminar la descarga.
Salió de UI.do_install y UI._on_done (tests/test_v362.py fija su comportamiento) para que también pueda usarlo QAM Rail."""
import sys
from pathlib import Path

from . import config, history, install, library, osver


def decide(inf: dict, rel: dict, view: str, compiled: bool, clean=None) -> str:
    """Qué toca al pedir instalar: «compiled» (nunca pisar lo compilado aquí), «windows», «nobuild», «ask» (limpia o por encima)
    o «download». view = builds que se muestran («linux» / «windows»)."""
    if inf["installed"] and compiled:
        return "compiled"
    assets = rel.get("assets") or []
    if (rel.get("win_assets") or []) and view == "windows":
        return "windows"
    if not assets:
        return "nobuild"
    if clean is None and inf["installed"] and inf["version"] and rel.get("tag") and rel["tag"] != inf["version"]:
        return "ask"
    return "download"


def prepare_linux(lid: str, state: dict) -> tuple:
    """Antes de instalar Linux en una carpeta que hoy abre Windows. Devuelve (error, cambiado): sin versión Linux no se instala encima."""
    if not (state.get("split") and state.get("active") == "windows"):
        return "", False
    if not state.get("linux"):
        return "La carpeta del juego solo tiene la versión de Windows: no instalo Linux encima", False
    osver.set_active(lid, "linux")      # el .toml apuntaba a windows/: sin esto el build de Linux se extraía ahí dentro
    return "", True


def queue(manager, e: dict, rel: dict, asset: dict, clean) -> bool:
    """Añade la descarga con lo que hace falta para instalarla sola. False si ya había una de este juego."""
    if any(d.meta.get("install") == e["id"] and d.state in ("queued", "active", "paused") for d in manager.list()):
        return False
    manager.add(asset["url"], config.path("downloads_dir"), name=asset["name"], sha256=asset.get("sha256"),
                meta={"install": e["id"], "version": rel.get("tag", ""), "asset": asset["name"], "title": e["name"], "clean": bool(clean)})
    return True


def finish(e: dict, archive, meta: dict, cfg: dict, lid_of, refresh=lambda: None, after_place=lambda: None) -> tuple:
    """Instala lo descargado, coloca tu copia del juego y lo anota en el historial. Devuelve (resultado, mensaje).
    Si falla, lo anota y deja pasar la excepción. refresh: avisa de que cambió lo instalado."""
    version = meta.get("version", "")
    try:
        res = install.install(e, archive, meta.get("asset", ""), version, clean=bool(meta.get("clean")))
        if res.get("repaired"):
            print(f"[instalar] {e['id']}: la versión nueva cambió de ejecutable ({res['repaired']} → {res['exe']}); .toml del launcher corregido",
                  file=sys.stderr, flush=True)
        refresh()
        linked = library.link_get(e["id"])
        if linked:
            library.place(e, linked, res["dir"])
            library.place_rom(e, linked)
            if cfg.get("link_in_project", True):
                library.place_default(e, linked, res["dir"])
            refresh()
            after_place()
        up = res.get("update") or {}
        history.record(res.get("launcher_id") or lid_of(), "actualizar" if up else "instalar", True, version, version=version)
    except Exception as ex:  # noqa: BLE001
        print(f"[instalar] {e['id']} {version}: FALLÓ ({type(ex).__name__}: {ex}); archivo {archive}", file=sys.stderr, flush=True)
        history.record(e.get("launcher_id") or e["id"], "instalar", False, f"{type(ex).__name__}: {ex}", version=version)
        raise
    extra = (f" · {up['replaced']} archivos reemplazados (copia en .hub-replaced)" if up.get("replaced") else "") + (f" · {len(up['skipped'])} respetados" if up.get("skipped") else "")
    saved = f" · tu copia anterior está en {Path(res['backup']).name} ({res['restored']} archivos recuperados)" if res.get("backup") else ""
    return res, f"{e['name']}: instalado{extra}{saved}"
