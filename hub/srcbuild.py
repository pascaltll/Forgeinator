"""v3.57 · Juegos que se compilan aquí (.toml con [update] type = "git-build"): saber si hay cambios y actualizar compilando aparte.
La compilación va en una copia del código (.hub-build-<id>); el juego que tienes solo se sustituye si sale bien."""
import os
import shutil
import subprocess
import threading
import time
import tomllib
from pathlib import Path

from . import build, config

CHECK_EVERY = 1800.0
_toml: dict = {}
_state: dict = {}
_busy: set = set()


def _git(repo, *args, timeout=60):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, timeout=timeout,
                          env=dict(os.environ, GIT_TERMINAL_PROMPT="0"))


def recipe(lid):
    """La receta del .toml, o None si el juego no se compila aquí. Con memoria (se pregunta en cada fotograma)."""
    t, got = _toml.get(lid, (0.0, None))
    if time.time() - t < 5:
        return got
    got = None
    try:
        d = tomllib.loads((config.LAUNCHER / "games" / f"{lid}.toml").read_text(encoding="utf-8"))
        u = d.get("update") or {}
        if u.get("build") and u.get("artifact"):          # aunque el tipo sea «none»: no se actualiza sola, pero sí a mano
            root = Path(os.path.expanduser(str(d["install_dir"])))
            repo = (root / str(u.get("source_repo") or ".")).resolve()
            if (repo / ".git").exists():
                vf = Path(os.path.expanduser(str(u.get("version_file") or ".built_commit")))
                got = {"lid": lid, "repo": repo, "remote": str(u.get("remote") or "origin"), "ref": str(u.get("ref") or "origin/main"),
                       "build": str(u["build"]), "build_in": list(u.get("build_in") or ["bash", "-c"]), "jobs": int(u.get("jobs") or 4),
                       "artifact": str(u["artifact"]), "version_file": vf if vf.is_absolute() else root / vf}
    except (OSError, ValueError, KeyError):
        pass
    _toml[lid] = (time.time(), got)
    return got


def read_state(r) -> dict:
    """{commit, built (fecha), news (cambios sin compilar)} leyendo git; no sale a internet."""
    try:
        built = r["version_file"].read_text(encoding="utf-8").strip()
    except OSError:
        built = ""
    try:
        when = (r["repo"] / r["artifact"]).stat().st_mtime
    except OSError:
        when = 0.0
    base = built or "HEAD"
    n = _git(r["repo"], "rev-list", "--count", f"{base}..{r['ref']}")
    return {"commit": built[:7], "built": when, "news": int(n.stdout.strip() or 0) if n.returncode == 0 else 0}


def status(lid, force=False):
    """Lo último que se sabe (None mientras se mira). La consulta a internet va en un hilo, cada media hora o al pedirla."""
    r = recipe(lid)
    if not r:
        return None
    t, got = _state.get(lid, (0.0, None))
    if (force or time.time() - t > CHECK_EVERY) and lid not in _busy:
        _busy.add(lid)

        def work():
            try:
                _git(r["repo"], "fetch", "--quiet", r["remote"], timeout=40)
                _state[lid] = (time.time(), read_state(r))
            except (OSError, ValueError, subprocess.SubprocessError):
                _state[lid] = (time.time(), {"commit": "", "built": 0.0, "news": 0})
            finally:
                _busy.discard(lid)
        threading.Thread(target=work, daemon=True).start()
    return got


def warm():
    """Al abrir Forgeinator: mira ya los juegos que se compilan aquí, para poder avisar al pulsar Jugar."""
    try:
        for f in (config.LAUNCHER / "games").glob("*.toml"):
            if not f.name.startswith("_"):
                status(f.stem)
    except OSError:
        pass


def news(lid) -> int:
    st = status(lid)                      # sin esperar: si aún no se sabe, 0 y se juega sin preguntar
    return st["news"] if st else 0


class Job(build.BuildJob):
    label = "ACTUALIZACIÓN"

    def __init__(self, entry, r):
        super().__init__(entry, "", r["build"], r["jobs"])
        self.r = r

    def run(self):
        r, self.state = self.r, "running"
        try:
            repo = r["repo"]
            self.stage = "Descargando cambios"
            if self.sh(["git", "-C", repo, "fetch", "--quiet", r["remote"]]):
                raise RuntimeError("no pude descargar los cambios")
            wt = repo.parent / f".hub-build-{r['lid']}"
            if (wt / ".git").exists():
                if self.sh(["git", "-C", wt, "checkout", "--quiet", "--detach", r["ref"]]):
                    raise RuntimeError(f"no pude preparar la copia para compilar ({wt})")
            elif self.sh(["git", "-C", repo, "worktree", "add", "--detach", wt, r["ref"]]):
                raise RuntimeError(f"no pude crear la copia para compilar ({wt})")
            sha = _git(wt, "rev-parse", "HEAD").stdout.strip()
            self.stage = "Compilando (tu juego sigue igual mientras tanto)"
            if self.sh(r["build_in"] + [r["build"].replace("$REPO", str(wt)).replace("$JOBS", str(self.jobs))]):
                raise RuntimeError("falló la compilación; sigue la versión que tenías")
            new = wt / r["artifact"]
            if self._stop or not (new.is_file() and os.access(new, os.X_OK)):
                raise RuntimeError("cancelado" if self._stop else "la compilación no dejó el ejecutable; sigue la versión que tenías")
            self.stage = "Cambiando el juego"
            cur = repo / r["artifact"]
            cur.parent.mkdir(parents=True, exist_ok=True)
            if cur.exists():
                shutil.copy2(cur, cur.with_name(cur.name + ".prev"))
            shutil.copy2(new, cur.with_name(cur.name + ".new"))
            os.replace(cur.with_name(cur.name + ".new"), cur)
            if self.sh(["git", "-C", repo, "merge", "--ff-only", "--quiet", sha]):
                self.line("aviso: el ejecutable es nuevo, pero no pude avanzar el código de la carpeta del juego")
            r["version_file"].parent.mkdir(parents=True, exist_ok=True)
            r["version_file"].write_text(sha + "\n", encoding="utf-8")
            self.state, self.stage = "done", "Actualizado y compilado"
        except Exception as ex:  # noqa: BLE001
            self.state = "cancelled" if self._stop else "error"
            self.error, self.stage = str(ex), "Cancelado" if self._stop else "Error"
            self.line("ERROR: " + str(ex))
        finally:
            _state.pop(r["lid"], None)
