"""v3.46 · Reparaciones que Forgeinator hace solo, sin preguntar, porque se pueden deshacer (se guarda copia; nada se borra).

  · juego de Windows apuntando al .exe sin script de arranque  → crea hub-run.sh y apunta el .toml a él
  · actualización que dejó el juego dentro de una subcarpeta   → la sube un nivel (lo reemplazado queda en .hub-replaced/)
  · contenedor que no arranca tras reiniciar                   → ver despierta.py (solo justo antes de jugar)"""
import os
import shutil
import stat
import sys
import tomllib
from pathlib import Path

from . import config, despierta, install, osver

BACKUP = ".antes-de-reparar"


def _log(msg):
    print(f"[reparar] {msg}", file=sys.stderr, flush=True)


def _load(lid):
    """(ruta del .toml, datos, carpeta de instalación) o (None, {}, None)."""
    f = config.LAUNCHER / "games" / f"{lid}.toml"
    try:
        t = tomllib.loads(f.read_text(encoding="utf-8"))
        d = t.get("install_dir") or ""
        return (f, t, Path(os.path.expanduser(d))) if d else (None, {}, None)
    except (OSError, ValueError):
        return None, {}, None


def running(folder: Path, proc: str = "/proc") -> bool:
    """¿Hay algún proceso ejecutándose desde esta carpeta?"""
    want = str(folder).rstrip("/") + "/"
    try:
        for d in os.listdir(proc):
            if d.isdigit() and int(d) != os.getpid():
                try:
                    with open(os.path.join(proc, d, "cmdline"), "rb") as fh:
                        if want in fh.read().decode("utf-8", "replace"):
                            return True
                except OSError:
                    continue
    except OSError:
        pass
    return False


def windows_script(lid) -> str:
    """El .toml apunta a un .exe: sin script, Linux no puede abrirlo."""
    f, t, d = _load(lid)
    run = t.get("run") or {}
    exe = str(run.get("exe") or "")
    if not f or not exe.lower().endswith(".exe") or run.get("bin") or not (d / exe).is_file():
        return ""
    sh = d / osver.RUNNER
    if not sh.exists():
        # la plantilla guarda el «C:» un nivel arriba (carpeta windows/); aquí el juego está en la raíz de su carpeta
        text = osver.runner_text(exe, osver.proton_path())
        if d.name != "windows":
            text = text.replace("$HERE/../", "$HERE/")
        sh.write_text(text, encoding="utf-8")
        sh.chmod(sh.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP)
    bak = f.with_name(f.name + BACKUP)
    if not bak.exists():
        shutil.copy2(f, bak)
    lines = f.read_text(encoding="utf-8").splitlines()
    lines = osver._set_kv(lines, "run", "exe", osver._q(osver.RUNNER))
    if run.get("executables"):
        lines = osver._set_kv(lines, "run", "executables", "[" + osver._q(osver.RUNNER) + "]")
    f.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return f"faltaba el script de arranque de Windows: lo creé para {exe}"


def nested_folder(lid) -> str:
    f, _, d = _load(lid)
    if not f or not d.is_dir():
        return ""
    n = install.nested_dir(d)
    if not n or running(d):
        return ""
    bak = f.with_name(f.name + BACKUP)
    if not bak.exists():
        shutil.copy2(f, bak)
    r = install.repair_folder(lid, d)
    return f"el juego había quedado dentro de «{n.name}/»: lo subí a su sitio" if r.get("ok") else ""


def game(lid) -> list:
    """Todo lo que se puede arreglar de un juego sin abrirlo."""
    out = []
    for fix in (nested_folder, windows_script):
        try:
            msg = fix(lid)
        except Exception as ex:  # noqa: BLE001 — una reparación que falla no puede impedir jugar
            _log(f"{lid}: {fix.__name__} falló: {ex}")
            continue
        if msg:
            _log(f"{lid}: {msg}")
            out.append(msg)
    return out


def before_play(lid) -> list:
    out = game(lid)
    _, t, d = _load(lid)
    run = t.get("run") or {}
    cmd = [str(x) for x in ([*run.get("bin", [])] if isinstance(run.get("bin"), list) else [])] + ([str(run["exe"])] if run.get("exe") else [])
    return out + despierta.prepare(cmd, d)


def scan(skip=()) -> dict:
    """Al abrir Forgeinator: repasa todos los juegos registrados (menos los que se están descargando)."""
    found = {}
    for f in sorted((config.LAUNCHER / "games").glob("*.toml")):
        lid = f.stem
        if lid.startswith("_") or lid in skip:
            continue
        msgs = game(lid)
        if msgs:
            found[lid] = msgs
    return found
