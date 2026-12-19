"""v3.48 · Qué se sabe de cada juego, guardado en estado.json: tu archivo (verificado, aceptado, rechazado, cambiado, falta),
con cuál se compiló y si el arte de Steam está completo. La ficha lo resume; «Ajustes del juego → Archivo» lo detalla."""
import json
import os
import threading
import time
from pathlib import Path

from . import config

_LOCK = threading.Lock()
_CACHE = {"sig": None, "data": {}}
MAX_REJECTED = 8


def _path() -> Path:
    return config.DATA / "estado.json"


def load() -> dict:
    """estado.json, releído solo si cambia."""
    p = _path()
    try:
        st = p.stat()
        sig = (str(p), st.st_mtime_ns, st.st_size)
    except OSError:
        return {}
    if _CACHE["sig"] != sig:
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            d = {}
        _CACHE["sig"], _CACHE["data"] = sig, d if isinstance(d, dict) else {}
    return _CACHE["data"]


def get(eid) -> dict:
    return load().get(eid) or {}


def _update(eid, fn):
    with _LOCK:
        data = dict(load())
        rec = dict(data.get(eid) or {})
        fn(rec)
        data[eid] = rec
        p = _path()
        try:
            p.parent.mkdir(parents=True, exist_ok=True)
            tmp = p.with_name(p.name + ".tmp")
            tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
            os.replace(tmp, p)
        except OSError:
            return
        _CACHE["sig"] = None


def _sig(path):
    try:
        st = Path(path).stat()
        return [st.st_size, st.st_mtime_ns]
    except OSError:
        return None


def note_file(eid, path, ok: bool, how: str = ""):
    """Resultado de comprobar un archivo. `ok` sin hash/serial («elegido manualmente», formato) queda como aceptado, no como verificado."""
    strong = how.startswith(("hash", "md5", "serial"))

    def fn(rec):
        rej = {k: v for k, v in (rec.get("rejected") or {}).items() if k != str(path)}
        if ok:
            rec["file"] = {"state": "verificado" if strong else "aceptado", "how": how, "path": str(path), "sig": _sig(path), "t": int(time.time())}
        else:
            rej[str(path)] = {"how": how, "t": int(time.time())}
            if (rec.get("file") or {}).get("path") == str(path):      # v3.55: ya no consta como aceptada
                rec.pop("file", None)
        rec["rejected"] = dict(list(rej.items())[-MAX_REJECTED:])
    _update(eid, fn)


def note_build(eid, path):
    _update(eid, lambda rec: rec.__setitem__("build", {"with": str(path or ""), "t": int(time.time())}))


def file_state(eid, link, proven=False):
    """(estado, frase). Estados: verificado · aceptado · cambiado · rechazado · funciona · falta."""
    rec = get(eid)
    f = rec.get("file") or {}
    if link:
        name = Path(link).name
        if not Path(link).exists():
            return "falta", f"Ya no está donde lo dejaste: {name}"
        if f.get("path") == str(link):
            if f.get("sig") and f["sig"] != _sig(link):
                return "cambiado", f"El archivo cambió desde que se comprobó: {name}"
            how = f.get("how") or ""
            if f["state"] == "verificado":
                return "verificado", f"Verificado ({how}): {name}"
            return "aceptado", f"Aceptado sin verificar: {name}"
        return "aceptado", f"Aceptado sin verificar: {name}"
    if proven:
        return "funciona", "El juego ya abre con sus datos"
    rej = rec.get("rejected") or {}
    if rej:
        return "rechazado", "Rechazado: " + Path(list(rej)[-1]).name + " no coincide"
    return "falta", "Falta tu archivo"


def built(eid) -> str:
    """'' si no consta compilación; si consta, la frase."""
    b = get(eid).get("build")
    if b:
        return "Compilado con " + Path(b["with"]).name if b.get("with") else "Compilado en este equipo"
    return ""


def art_state(appid, grids, steam_file) -> str:
    """'completo' o 'falta: carátula, fondo…' según lo que Steam tiene guardado para el acceso."""
    names = {"portrait": "carátula", "banner": "banner", "hero": "fondo", "logo": "logo"}      # el icono no: Steam casi no lo muestra
    miss = [v for k, v in names.items() if not steam_file(grids, appid, k)]
    return "completo" if not miss else "falta: " + ", ".join(miss)
