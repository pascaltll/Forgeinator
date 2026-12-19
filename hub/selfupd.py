"""Juegos que se actualizan solos (v3.37).

Algunos ports (BT3, BT4, Hercules…) traen su propio actualizador: descargan la release a `update/` y la aplican al reiniciar el juego.
Hub solo conocía SU registro (`.release_version`), así que tras una actualización del propio juego seguía diciendo «versión X» y ofrecía
ACTUALIZAR a lo que ya se había pasado (incluso a una más antigua). Aquí Hub deja una huella de lo que instaló y la compara con lo que hay
en disco: si cambió, el juego se actualizó solo y Hub deja de dar por buena su versión.

    huella(dir)         → {archivo: [tamaño, mtime_ns]} de lo que identifica a la instalación (ejecutables, ficheros *VERSION*)
    marcar(dir, tag)    → guarda la huella junto a la versión que Hub instaló (`.hub-installed.json`)
    estado(dir)         → {own, changed, staged, game_version}
    mas_nueva(a, b)     → ¿la etiqueta `a` es posterior a `b`? (compara números; si no se puede, distinta)
"""
import json
import os
import re
from pathlib import Path

REGISTRO = ".hub-installed.json"
_VERSION_RE = re.compile(r"version", re.I)
_MAX = 8
_GRANDE = 1_000_000


def numeros(tag) -> tuple:
    """«v0.1.40.0-R4.6» → (0, 1, 40, 0, 4, 6). Vacío si no hay números."""
    return tuple(int(x) for x in re.findall(r"\d+", str(tag or "")))


def mas_nueva(a, b) -> bool:
    """¿`a` es posterior a `b`? Con números comparables, solo si es mayor (no ofrece volver atrás); si no, vale «distinta»."""
    a, b = str(a or ""), str(b or "")
    na, nb = numeros(a), numeros(b)
    if na and nb:
        return na > nb
    return a != b


def _candidatos(d: Path) -> list:
    out = []
    try:
        for de in os.scandir(d):
            if not de.is_file(follow_symlinks=False) or de.name.startswith(".") or de.name.endswith((".txt.bak", ".log")):
                continue
            st = de.stat(follow_symlinks=False)
            if _VERSION_RE.search(de.name) or (st.st_size >= _GRANDE and os.access(de.path, os.X_OK)):
                out.append((de.name, st))
    except OSError:
        pass
    return sorted(out, key=lambda t: t[0])[:_MAX]


def huella(d) -> dict:
    return {n: [st.st_size, st.st_mtime_ns] for n, st in _candidatos(Path(d))}


def _leer(d: Path):
    try:
        r = json.loads((d / REGISTRO).read_text(encoding="utf-8"))
        return r if isinstance(r, dict) and isinstance(r.get("files"), dict) else None
    except (OSError, ValueError):
        return None


def marcar(d, tag: str = "") -> bool:
    """Guarda lo que hay ahora como «lo que Hub instaló». Se llama justo al terminar una instalación."""
    d = Path(d)
    try:
        (d / REGISTRO).write_text(json.dumps({"tag": tag, "files": huella(d)}, ensure_ascii=False), encoding="utf-8")
        return True
    except OSError:
        return False


def _adoptar(d: Path):
    """Instalación anterior a esta función: si nada es más nuevo que el sello de Hub (`.release_version`), esa es la huella de partida.
    Si algo es más nuevo no se sabe quién lo cambió, y no se inventa nada (se deja sin registro)."""
    try:
        sello = (d / ".release_version").stat().st_mtime_ns
    except OSError:
        return None
    h = huella(d)
    if any(m > sello + 5_000_000_000 for _, m in h.values()):
        return None
    marcar(d, "")
    return _leer(d)


def _propio(d: Path) -> bool:
    if (d / "update").is_dir():
        return True
    try:
        for de in os.scandir(d):
            if de.is_file() and re.search(r"updater|^update[-_.]", de.name, re.I):
                return True
    except OSError:
        pass
    return False


def _preparada(d: Path, desde_ns: int):
    """Release que el juego ya bajó a `update/` y aún no aplicó: (nombre, tamaño, mtime) o None."""
    try:
        zs = [de for de in os.scandir(d / "update") if de.is_file() and de.name.lower().endswith((".zip", ".tar.gz", ".tgz", ".7z"))]
    except OSError:
        return None
    nuevos = [(de.name, de.stat().st_size, de.stat().st_mtime) for de in zs if de.stat().st_mtime_ns > desde_ns]
    return max(nuevos, key=lambda t: t[2]) if nuevos else None


def version_del_juego(d) -> str:
    """Primera línea útil de un fichero *VERSION*.txt del propio juego (p. ej. BT4_VERSION.txt)."""
    for n, _ in _candidatos(Path(d)):
        if _VERSION_RE.search(n) and n.lower().endswith((".txt", ".json", ".md")):
            try:
                for ln in (Path(d) / n).read_text(encoding="utf-8", errors="replace").splitlines():
                    if ln.strip():
                        return ln.strip()[:60]
            except OSError:
                pass
    return ""


def estado(d) -> dict:
    """{own: trae actualizador propio, changed: el juego cambió desde que Hub lo instaló, staged: release ya bajada y sin aplicar, game_version}."""
    d = Path(d)
    r = {"own": False, "changed": False, "staged": None, "game_version": ""}
    if not d.is_dir():
        return r
    r["own"] = _propio(d)
    if not r["own"]:
        return r                       # sin actualizador propio, lo único que cambia la instalación es Hub
    reg = _leer(d) or _adoptar(d)
    ahora = huella(d)
    if reg:
        antes = reg["files"]
        r["changed"] = any(antes.get(n) != v for n, v in ahora.items()) or any(n not in ahora for n in antes)
    base = max((m for _, m in ahora.values()), default=0)
    r["staged"] = _preparada(d, base)
    r["game_version"] = version_del_juego(d)
    return r


def hay_actualizacion(inf: dict, tag: str) -> bool:
    """¿Se ofrece ACTUALIZAR a `tag`? Solo si es posterior a lo instalado, y no si el juego se actualizó solo (no se sabe en qué versión está)."""
    if not (inf.get("version") and tag):
        return False
    from . import srcbuild                       # v3.57: lo que compilas aquí no se «actualiza» con la versión publicada
    if inf.get("launcher_id") and srcbuild.recipe(inf["launcher_id"]):
        return False
    if (inf.get("selfupd") or {}).get("changed"):
        return False
    return mas_nueva(tag, inf["version"])
