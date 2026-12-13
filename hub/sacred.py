"""v3.53 · SacredFire (CTR Nitro-Fueled): si su lanzador no tiene carpeta del juego, se le anota la tuya.
Solo usa la biblioteca estándar: también lo llama hub/playdirect.py. Nunca cambia una carpeta ya elegida."""
import os
import struct
import time
from pathlib import Path

TITLES = ("CUSA13795", "CUSA14876")
UPDATE = "01.21"


def sfo(path) -> dict:
    """Los textos de un param.sfo de PS4 ({} si no se puede leer)."""
    try:
        d = Path(path).read_bytes()
        if d[:4] != b"\0PSF":
            return {}
        keys, data, n = struct.unpack_from("<III", d, 8)
        out = {}
        for i in range(n):
            k, fmt, size, _max, off = struct.unpack_from("<HHIII", d, 20 + i * 16)
            if fmt != 0x0404:                 # 0x0404 = entero; el resto, texto
                name = d[keys + k:d.index(b"\0", keys + k)].decode()
                out[name] = d[data + off:data + off + size].rstrip(b"\0").decode(errors="ignore")
        return out
    except (OSError, ValueError, struct.error):
        return {}


def complete(folder) -> bool:
    """¿Es el juego con la actualización ya aplicada (lo que el lanzador llama «completo»)?"""
    f = Path(folder)
    info = sfo(f / "sce_sys" / "param.sfo")
    return (f / "eboot.bin").is_file() and info.get("TITLE_ID") in TITLES and info.get("APP_VER") == UPDATE


def find(places) -> str:
    for base in places:
        for pat in ("CUSA*", "*/CUSA*"):
            for f in sorted(Path(base).expanduser().glob(pat)):
                if complete(f):
                    return str(f.resolve())
    return ""


def data_dir() -> Path:
    env = os.environ.get("BB_DATA_DIR")
    return Path(env) if env else Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "sacredfire"


def chosen() -> str:
    """La carpeta que el lanzador tiene anotada, si de verdad es el juego completo; "" si no."""
    try:
        for line in (data_dir() / "launcher.ini").read_text(encoding="utf-8", errors="replace").splitlines():
            k, _, v = line.partition("=")
            if k.strip() == "game_dir" and v.strip():
                return v.strip() if complete(v.strip()) else ""
    except OSError:
        pass
    return ""


_seen: list = [0.0, ""]


def folder_for(entry) -> str:
    """Para la interfaz: la carpeta del juego de esta tarjeta, si es la de SacredFire. Con memoria: se pregunta en cada fotograma."""
    if str(entry.get("repo") or "").lower() != "ryu7w7/octr-nitrofueled-pc":
        return ""
    if time.time() - _seen[0] > 5:
        _seen[:] = [time.time(), chosen()]
    return _seen[1]


def prepare(cmd, places=None) -> str:
    """Antes de abrir SacredFire. Devuelve la carpeta que anotó, o "" si no hizo nada."""
    if not any("sacredfire" in Path(str(c)).name.lower() for c in cmd):
        return ""
    ini = data_dir() / "launcher.ini"
    text = ini.read_text(encoding="utf-8", errors="replace") if ini.is_file() else ""
    for line in text.splitlines():
        k, _, v = line.partition("=")
        if k.strip() == "game_dir" and v.strip() and Path(v.strip()).is_dir():
            return ""
    found = find(places or [Path.home() / "Games"])
    if not found or not ini.parent.is_dir():
        return ""
    kept = [ln for ln in text.splitlines() if ln.partition("=")[0].strip() != "game_dir"]
    ini.write_text("\n".join(kept + [f"game_dir={found}"]) + "\n", encoding="utf-8")
    return found
