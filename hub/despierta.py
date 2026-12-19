"""v3.46 · Deja listo el contenedor de un juego ANTES de abrirlo. Solo biblioteca estándar: lo usa también playdirect.py.

Tras reiniciar el equipo, `podman start` falla con «creating resolv.conf» porque falta una carpeta temporal; y si el contenedor lo arranca el
propio juego, Steam lo deja «abierto» para siempre. Se crea la carpeta y se arranca fuera del juego, con systemd-run."""
import os
import re
import subprocess
import sys
from pathlib import Path

_ENTER = re.compile(r"(distrobox\s+enter|podman\s+start)\s+(?:-{1,2}[\w-]+\s+)*['\"]?([A-Za-z0-9][\w.-]*)")


def find(cmd=(), cwd=None) -> dict:
    """{contenedor: True si hay que arrancarlo} que menciona el comando o el script que ejecuta. Con `podman start` el script ya lo
    arranca él: solo se le prepara la carpeta."""
    words = [str(c) for c in cmd]
    texts = [" ".join(words)]
    for w in words:
        p = Path(w) if os.path.isabs(w) or not cwd else Path(cwd) / w
        try:
            if p.suffix == ".sh" and p.is_file() and p.stat().st_size < 65536:
                texts.append(p.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            pass
    out = {}
    for t in texts:
        for line in t.splitlines():
            if not line.lstrip().startswith("#"):
                for how, name in _ENTER.findall(line):
                    out[name] = out.get(name, False) or how.startswith("distrobox")
    return out


def wake(name: str, start: bool = True, run=subprocess.run) -> str:
    """'' si no había nada que hacer; si no, qué se hizo. Nunca lanza excepciones: el juego se abre igual."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("LD_")}
    runtime = env.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}"
    try:
        r = run(["podman", "inspect", "-f", "{{.State.Running}} {{.Id}}", name], capture_output=True, text=True, timeout=10, env=env)
        parts = (r.stdout or "").split()
        if r.returncode != 0 or len(parts) != 2 or parts[0] == "true" or not re.fullmatch(r"[0-9a-f]{12,}", parts[1]):
            return ""
        (Path(runtime) / "containers" / "overlay-containers" / parts[1] / "userdata").mkdir(parents=True, exist_ok=True)
        if not start:
            return f"contenedor «{name}» preparado"
        r = run(["systemd-run", "--user", "--wait", "--collect", "--quiet", "-p", "LimitNOFILE=524288",
                 "-p", "KillMode=process",       # si no, al acabar la orden systemd mata también el contenedor
                 "podman", "start", name],
                capture_output=True, text=True, timeout=60, env=env)
        return f"contenedor «{name}» arrancado" if r.returncode == 0 else f"no pude arrancar el contenedor «{name}» (código {r.returncode})"
    except (OSError, subprocess.SubprocessError) as ex:
        return f"contenedor «{name}»: {ex}"


def prepare(cmd=(), cwd=None) -> list:
    done = [m for m in (wake(n, s) for n, s in find(cmd, cwd).items()) if m]
    for m in done:
        print(f"[reparar] {m}", file=sys.stderr, flush=True)
    return done
