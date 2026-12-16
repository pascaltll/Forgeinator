"""v3.63 · Instalar una versión concreta sin interfaz (lo usa forgeinatord; el cliente es la página de QAM Rail).
Descarga con SHA-256 como la interfaz y termina con instalar.finish. Ante la duda, se niega: se hace en la app."""
import itertools
import json
import os
import sys
import threading
import time
from pathlib import Path

from . import catalog, config, downloads, github, install, instalar, juegos, nuevo, osver, srcbuild, versiones

ACTIVE = ("queued", "downloading", "installing")


def running(folder) -> bool:
    """¿Hay algún proceso trabajando desde la carpeta del juego (o lanzado desde ella)?"""
    base = os.path.realpath(str(folder))
    inside = lambda p: p == base or p.startswith(base + "/")     # noqa: E731
    for d in Path("/proc").iterdir():
        if not d.name.isdigit() or int(d.name) == os.getpid():
            continue
        try:
            if inside(os.readlink(d / "cwd")) or any(inside(a) for a in (d / "cmdline").read_bytes().decode("utf-8", "replace").split("\0")):
                return True
        except OSError:
            continue
    return False


def _hub_downloading(eid: str) -> bool:
    try:
        items = json.loads((config.DATA / "downloads.json").read_text(encoding="utf-8"))
        return any((d.get("meta") or {}).get("install") == eid and d.get("state") in ("queued", "active") for d in items)
    except (OSError, ValueError, AttributeError, TypeError):
        return False


def resolve(lid: str, tag: str) -> dict:
    """Lo que hay que saber antes de instalar (lee el disco y, si la caché es vieja, consulta GitHub)."""
    entries, games = catalog.load(), install.launcher_games()
    index = install.build_index(games, entries)
    entry = inf = None
    for e in entries:
        i = install.installed_info(e, games, entries, index)
        if i["installed"] and i.get("launcher_id") == lid:
            entry, inf = e, i
            break
    if not entry:
        return {"entry": None}
    rel = github.latest(versiones.cached_name(entry["repo"]), config.settings().get("arch", "x86_64"),
                        filt=entry.get("asset_filter", ""), tag=tag) if entry.get("repo") else {}
    return {"entry": entry, "inf": inf, "rel": rel, "compiled": bool(srcbuild.recipe(lid)), "os": osver.state(lid),
            "running": running(inf["dir"]), "busy": _hub_downloading(entry["id"])}


def refusal(f: dict, tag: str, clean) -> str:
    """'' si se puede instalar; si no, por qué. Puro (probado)."""
    if not f.get("entry"):
        return "no conozco ese juego"
    inf, rel = f["inf"], f.get("rel") or {}
    if not inf.get("installed"):
        return "el juego no está instalado"
    if f.get("running"):
        return "el juego está abierto: ciérralo primero"
    if f.get("compiled"):
        return "este juego está compilado aquí: actualízalo en Forgeinator"
    if f.get("os", {}).get("split") and f["os"].get("active") == "windows":
        return "abre la versión de Windows: cámbiala en Forgeinator"
    if f.get("busy"):
        return "ya hay una descarga de este juego"
    if rel.get("tag") != tag:
        return f"la versión {tag} no está en la lista de GitHub"
    assets = rel.get("assets") or []
    if not assets or (assets[0].get("class") or {}).get("os") == "windows":
        return "esa versión no trae un build de Linux: instálala en Forgeinator"
    if inf.get("version") == tag:
        return f"ya tienes la {tag}"
    if not isinstance(clean, bool):
        return "falta elegir instalación limpia o por encima"
    return ""


class Jobs:
    def __init__(self, resolve=resolve, manager=None, finish=instalar.finish, publish=juegos.publish, wait=time.sleep,
                 new_facts=nuevo.facts, to_steam=nuevo.to_steam):
        self.new_facts, self.to_steam = new_facts, to_steam
        self.resolve, self.finish, self.publish, self.wait = resolve, finish, publish, wait
        self._new_manager = manager or (lambda: downloads.Manager(state_file=config.DATA / "service-games.json", max_active=1))
        self._mgr = None
        self._jobs = {}
        self._ids = itertools.count(1)
        self._lock = threading.Lock()
        self.last_activity = time.time()

    def busy(self) -> bool:
        return any(j["state"] in ACTIVE for j in list(self._jobs.values()))

    def list(self) -> list:
        return [dict(j) for j in list(self._jobs.values())]

    def start(self, lid: str, tag: str, clean) -> str:
        """Comprueba y arranca. ValueError con el motivo si no se puede."""
        return self._begin(lid, tag, clean, lambda: self.resolve(lid, tag), lambda f: refusal(f, tag, clean))

    def start_new(self, eid: str, tag: str) -> str:
        """Lo mismo para un juego del catálogo sin instalar; al terminar se añade a Steam."""
        return self._begin(eid, tag, False, lambda: {**self.new_facts(eid, tag), "new": True}, lambda f: nuevo.refusal(f, tag))

    def _begin(self, ident: str, tag: str, clean, resolve_, refuse) -> str:
        with self._lock:                                  # dos peticiones seguidas no pueden instalar el mismo juego a la vez
            if any(j["id"] == ident and j["state"] in ACTIVE for j in self._jobs.values()):
                raise ValueError("ya se está instalando")
            facts = resolve_()
            why = refuse(facts)
            if why:
                raise ValueError(why)
            if self._mgr is None:
                self._mgr = self._new_manager()
            jid = f"g{next(self._ids)}"
            job = self._jobs[jid] = {"job": jid, "id": ident, "tag": tag, "title": str(facts["entry"].get("name") or ident), "state": "queued", "progress": 0.0, "message": ""}
        threading.Thread(target=self._run, args=(job, facts, tag, clean), daemon=True).start()
        return jid

    def _run(self, job, facts, tag, clean):
        e, asset = facts["entry"], facts["rel"]["assets"][0]
        try:
            # «service», no «install»: si la interfaz abre este archivo de estado no debe instalarlo ella también
            d = self._mgr.add(asset["url"], config.path("downloads_dir"), name=asset["name"], sha256=asset.get("sha256"),
                              meta={"service": e["id"], "version": tag, "asset": asset["name"], "title": e["name"], "clean": clean})
            job["state"] = "downloading"
            while d.state in ("queued", "active"):
                job["progress"] = round(d.progress, 3)
                self.last_activity = time.time()
                self.wait(0.5)
            if d.state != "done":
                raise ValueError(d.error or f"descarga {d.state}")
            new = facts.get("new")
            if not new and running(facts["inf"]["dir"]):    # pudo abrirse mientras bajaba
                raise ValueError("el juego se abrió: ciérralo y vuelve a intentarlo")
            job.update(state="installing", progress=1.0)
            res, msg = self.finish(e, d.path, d.meta, config.settings(), lambda: facts["inf"].get("launcher_id") or e.get("launcher_id") or e["id"])
            if new:                                         # instalado queda aunque Steam falle: se dice y se puede reintentar en la app
                why = self.to_steam(e, (res or {}).get("launcher_id") or e.get("launcher_id") or e["id"])
                msg += f" · no se pudo añadir a Steam: {why}" if why else " · añadido a Steam"
            job.update(state="done", message=msg)
            self.publish()
        except Exception as ex:  # noqa: BLE001
            print(f"[trabajos] {job['id']} {tag}: {type(ex).__name__}: {ex}", file=sys.stderr, flush=True)
            job.update(state="error", message=str(ex))
        finally:
            self.last_activity = time.time()


def command(args: list) -> dict:
    """La orden que usa QAM Rail: `install <id> <versión> clean|over`, `new <id-catálogo> <versión>` o `jobs`. Habla con forgeinatord."""
    from . import service
    try:
        if args[:1] == ["jobs"]:
            try:
                return {"ok": True, "jobs": service.call("games.jobs", start=False)}
            except service.ServiceError:
                return {"ok": True, "jobs": []}               # sin servicio, o uno antiguo: no hay trabajos
        new = args[:1] == ["new"] and len(args) == 3
        if not new and (args[:1] != ["install"] or len(args) != 4 or args[3] not in ("clean", "over")):
            return {"ok": False, "error": "orden no válida"}
        if ("games.new" if new else "games.install") not in service.call("ping").get("methods", []):
            if any(d.get("state") in ("queued", "active") for d in service.call("downloads.list")):
                return {"ok": False, "error": "el servicio de descargas es antiguo y está ocupado: inténtalo al terminar"}
            service.call("shutdown")                          # libre: se apaga y la siguiente llamada arranca el nuevo
            time.sleep(1.5)
        if new:
            return {"ok": True, **service.call("games.new", {"id": args[1], "tag": args[2]}, timeout=60)}
        return {"ok": True, **service.call("games.install", {"id": args[1], "tag": args[2], "clean": args[3] == "clean"}, timeout=60)}
    except OSError as ex:
        return {"ok": False, "error": str(ex)}


if __name__ == "__main__":
    print(json.dumps(command(sys.argv[1:]), ensure_ascii=False))
