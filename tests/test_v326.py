"""v3.26/3.27 · La referencia de foco es la ventana propia (abierto desde el QAM se ignoraba el mando), sin tocar pygame."""
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pytest

pytest.importorskip("pygame")
from hub import ui  # noqa: E402


def hub(own):
    u = ui.UI.__new__(ui.UI)
    u.gs_base, u.gs_now, u.mute_until = None, None, 0.0
    u._own_window = lambda smp: smp["win"] == own
    return u


def feed(u, win, app):
    u._gs_changed({"win": win, "app": app, "kbd": ""})
    return u._gs_over()


def test_primera_lectura_de_steam_no_bloquea_el_mando():
    u = hub(own=67)
    feed(u, 39, 769)
    feed(u, 39, None)            # lectura a medias
    assert u.gs_base is None
    feed(u, 39, 114)             # ventana de Steam con otra app
    assert feed(u, 67, 114) is False
    assert feed(u, 67, 769) is True      # menú de Steam encima
    assert feed(u, 85, 129) is True      # otra ventana
    assert feed(u, 67, 129) is False     # el QAM le cambió la app: sigue siendo Hub


def test_ventana_propia_por_pid(monkeypatch):
    calls = []

    def run(cmd, **kw):
        calls.append((cmd, kw["env"].get("DISPLAY")))
        pid = os.getpid() if cmd[2] == "5" else 1
        return subprocess.CompletedProcess(cmd, 0, f"_NET_WM_PID(CARDINAL) = {pid}\n", "")

    monkeypatch.setattr(ui.subprocess, "run", run)
    u = ui.UI.__new__(ui.UI)
    assert u._own_window({"win": 5, "display": ":0"}) is True
    assert u._own_window({"win": 6, "display": ":0"}) is False
    assert u._own_window({"win": 5, "display": ":0"}) is True
    assert len(calls) == 2 and calls[0][1] == ":0"          # se recuerda por ventana
    assert u._own_window({"win": None}) is False


def test_no_se_usa_get_wm_info():
    assert "get_wm_info()" not in Path(ui.__file__).read_text(encoding="utf-8").replace("get_wm_info(): cerraba", "")
