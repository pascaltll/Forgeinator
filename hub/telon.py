"""v3.48 · «Telón» del arranque: la pantalla de carga de Forgeinator tapa la de Steam hasta que el juego tiene la suya.

Al pedir un juego, Steam pone su propia interfaz delante (su logo) y cortaba nuestra animación. Si la ventana de Forgeinator se presenta a
gamescope como parte de la interfaz de Steam (STEAM_GAME=769), se ve encima; en cuanto el juego toma el foco, gamescope lo pone delante solo.
Se deshace si el juego no abre. Sin xdotool/xprop no hace nada."""
import os
import subprocess

STEAM_UI = "769"


def _out(run, *argv) -> str:
    try:
        return run(list(argv), capture_output=True, text=True, timeout=3).stdout or ""
    except (OSError, subprocess.SubprocessError):
        return ""


def put(pid=None, run=subprocess.run) -> dict:
    """Pone el telón. Devuelve {ventana: valor anterior} para drop()."""
    token = {}
    for w in _out(run, "xdotool", "search", "--pid", str(pid or os.getpid())).split():
        old = _out(run, "xprop", "-id", w, "STEAM_GAME")
        token[w] = old.rsplit("=", 1)[-1].strip() if "=" in old else ""
        _out(run, "xprop", "-id", w, "-f", "STEAM_GAME", "32c", "-set", "STEAM_GAME", STEAM_UI)
    return token


def drop(token: dict, run=subprocess.run) -> None:
    for w, old in (token or {}).items():
        if old.isdigit():
            _out(run, "xprop", "-id", w, "-f", "STEAM_GAME", "32c", "-set", "STEAM_GAME", old)
        else:
            _out(run, "xprop", "-id", w, "-remove", "STEAM_GAME")
