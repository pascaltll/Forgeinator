"""v3.51 · «¿Cuál de mis copias sirve?»: los archivos que ya tienes que pueden ser de este juego, cada uno con su veredicto."""
import os
import re
import time
import zipfile
from pathlib import Path

from . import fondo, formats, library, roms
from . import rejected

DISC = {".iso", ".bin", ".img", ".cue", ".ccd", ".chd", ".mdf"}
ORDER = {"si": 0, "duda": 1, "no": 2}


def _words(s) -> set:
    return set(re.sub(r"[^a-z0-9]+", " ", str(s).lower()).split())


def holds_disc(path) -> bool:
    """¿El .zip lleva un disco dentro? El del propio port (programa y bibliotecas) no es una copia del juego."""
    try:
        with zipfile.ZipFile(path) as z:
            # por tamaño: el port trae su BIOS «.bin» de 512 KB, que no es un disco
            return any(Path(i.filename).suffix.lower() in DISC and i.file_size >= 16 << 20 for i in z.infolist())
    except (OSError, zipfile.BadZipFile):
        return True                  # a medias o raro: que se vea, sin darlo por bueno


def verdict(path, req: dict):
    """("si"|"duda"|"no", motivo corto)."""
    p = Path(path)
    try:
        part = library.missing_part(p)
        if part:
            return "no", f"falta {part}"
        if p.suffix.lower() == ".zip":
            r = formats.peek_zip(str(p), req)
            return ("si", r["how"]) if r.get("ok") else ("duda", "comprimido")
        if p.suffix.lower() in (".7z", ".rar", ".chd"):
            return "duda", "comprimido"
        other = library.wrong_disc(p, req)
        if other:
            return "no", other
        data = p.resolve().with_suffix(".img") if p.suffix.lower() == ".ccd" else p
        if req.get("serials"):
            if p.suffix.lower() == ".cue":
                m = re.search(r'FILE\s+"([^"]+)"', p.read_text(errors="ignore"))
                data = p.parent / m.group(1) if m else p
            s = library.scan_serial(data, req["serials"])
            return ("si", s) if s else ("duda", "sin comprobar")
        if any(req.get(k) for k in ("sha1", "crc32", "md5")) and p.stat().st_size <= 1 << 30:
            r = library.match(p, req)
            return ("si", r["how"]) if r["ok"] else ("no", "no es el que pide")
        return "duda", "sin comprobar"
    except OSError:
        return "duda", "no se pudo leer"


def _once(paths) -> list:
    """v3.54: un archivo con dos nombres (enlace duro en la biblioteca y en el proyecto) sale una vez."""
    out: dict = {}
    for p in paths:
        try:
            st = os.stat(p)
            out.setdefault((st.st_dev, st.st_ino), p)
        except OSError:
            out.setdefault(p, p)
    return list(out.values())


def collect(entry, index, extra_dirs=(), limit=8) -> list:
    """[(veredicto, motivo, ruta)], las que sirven primero. Entra lo que se llama como el juego, lo que dice ser uno de sus
    discos y lo incompleto que acabas de copiar."""
    req = entry.get("requires") or {}
    want = roms.canon(entry.get("platform", ""))
    names = [_words(t) for t in fondo.titles(entry, entry.get("group") or entry["name"])]
    paths = [x["p"] for x in index if roms.same_plat(want, x["plat"])]
    for d in extra_dirs:
        d = Path(os.path.expandvars(str(d))).expanduser()
        if d.is_dir():
            paths += [str(f) for f in d.iterdir() if f.is_file() and f.suffix.lower() in DISC | formats.ARCHIVES]
    paths = list(dict.fromkeys(p for p in paths if Path(p).suffix.lower() in DISC | formats.ARCHIVES))
    paths = _once(paths)
    indexed = {os.path.splitext(p)[0].lower() for p in paths if Path(p).suffix.lower() in (".cue", ".ccd")}
    out = []
    for p in paths:
        base, ext = os.path.splitext(p)
        if ext.lower() in (".bin", ".img") and base.lower() in indexed:       # ya sale por su .cue / .ccd
            continue
        if ext.lower() == ".zip" and not holds_disc(p):
            continue
        named = any(w and w <= _words(Path(p).stem) for w in names)
        v = None
        if not named:
            try:
                fresh = time.time() - os.path.getmtime(p) < 86400
            except OSError:
                continue
            if ext.lower() not in DISC or not (req.get("serials") or fresh):
                continue
            v = verdict(p, req) if len(paths) <= 150 or fresh else None
            if not v or not (v[0] == "si" or (fresh and v[1].startswith("falta"))):
                continue
        said = rejected.why(entry.get("id", ""), copy=p)
        out.append((*(("no", said) if said else (v or verdict(p, req))), p))
    return sorted(out, key=lambda r: (ORDER[r[0]], Path(r[2]).name.lower()))[:limit]


def label(row) -> str:
    v, why, path = row
    head = {"si": "✓ Sirve", "duda": "? " + why.capitalize(), "no": "✗ " + (why[:1].upper() + why[1:])}[v]
    return f"{head}  ·  {Path(path).name}"


def need_line(req: dict) -> str:
    """Lo que pide el port, en una línea y sin jerga."""
    req = req or {}
    region = f" ({req['region']})" if req.get("region") else ""
    ser = req.get("serials") or []
    if ser:
        return f"Disco{region}: " + (", ".join(ser) if len(ser) <= 3 else f"{ser[0]} a {ser[-1]}")
    if any(req.get(k) for k in ("sha1", "crc32", "md5")):
        return f"Una copia exacta{region}; se comprueba sola"
    if req.get("formats"):
        return f"Un archivo {' o '.join(req['formats'])}{region}"
    return "Sin datos: este port no dice qué versión quiere"


_problems: dict = {}


def problem(path, req: dict) -> str:
    """Por qué la copia enlazada NO sirve («» si sirve o no se sabe). Con memoria: se consulta en cada fotograma."""
    try:
        st = os.stat(path)
    except (OSError, TypeError):
        return ""
    key = (str(path), st.st_size, st.st_mtime_ns, tuple((req or {}).get("serials") or ()))
    hit = _problems.get(key)
    if not hit or time.time() - hit[0] > 5:          # el .img que faltaba puede llegar en cualquier momento
        part = library.missing_part(path)
        try:
            other = "" if part else library.wrong_disc(path, req)
        except OSError:
            other = ""
        why = f"Falta «{part}»" if part else f"Es {other}, otra versión" if other else ""
        hit = _problems[key] = (time.time(), why)
    return hit[1]
