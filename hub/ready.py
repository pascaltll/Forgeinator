"""v3.54 · «Datos ya preparados»: el juego tiene lo suyo DENTRO de su carpeta, así que no hay que pedir el archivo."""
import time
from pathlib import Path

from . import sacred

# default.xbe / default.xex solo salen de un disco instalado: ningún port los publica.
_MARKS = tuple(f"{base}/{exe}" for base in ("userdata/game", "game", "extracted", "assets") for exe in ("default.xbe", "default.xex"))
_seen: dict = {}


def scan(install_dir) -> str:
    """La carpeta con los datos del juego, o "" si no los tiene."""
    d = Path(install_dir)
    for root in (d, d / "linux", d / "windows"):
        for mark in _MARKS:
            if (root / mark).is_file():
                return str((root / mark).parent)
        for found in list(root.glob("game/EBOOT.ELF")) + list(root.glob("*/game/EBOOT.ELF")):     # PSP: descifrado desde tu disco
            return str(found.parent)
    return ""


def folder_for(entry, install_dir="") -> str:
    """Para la ficha. Con memoria: se pregunta en cada fotograma."""
    found = sacred.folder_for(entry)
    if found or not install_dir:
        return found
    t, path = _seen.get(str(install_dir), (0.0, ""))
    if time.time() - t > 5:
        path = scan(install_dir)
        _seen[str(install_dir)] = (time.time(), path)
    return path
