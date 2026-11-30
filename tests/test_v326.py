"""v3.26 · Abierto desde el QAM, Hub tomaba la ventana de Steam como suya y descartaba el mando."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pytest

pytest.importorskip("pygame")
from hub import ui  # noqa: E402


def hub(own):
    u = ui.UI.__new__(ui.UI)
    u.gs_base, u.gs_now, u.mute_until = None, None, 0.0
    u._own_window = lambda: own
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
