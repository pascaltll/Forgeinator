"""v3.27 · Abierto desde el QAM, «Preparar Steam» creía estar en el escritorio."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pytest  # noqa: E402

from hub import steamsetup  # noqa: E402

VARS = ("GAMESCOPE_WAYLAND_DISPLAY", "SteamGamepadUI", "SteamDeck", "XDG_CURRENT_DESKTOP")


@pytest.fixture
def limpio(monkeypatch):
    for v in VARS:
        monkeypatch.delenv(v, raising=False)
    return monkeypatch


def test_sin_variables_manda_el_proceso(limpio):
    limpio.setattr(steamsetup, "gamescope_running", lambda: True)
    assert steamsetup.in_game_mode()
    limpio.setattr(steamsetup, "gamescope_running", lambda: False)
    assert not steamsetup.in_game_mode()


def test_en_el_escritorio_un_gamescope_suelto_no_cuenta(limpio):
    limpio.setenv("XDG_CURRENT_DESKTOP", "KDE")
    limpio.setattr(steamsetup, "gamescope_running", lambda: True)
    assert not steamsetup.in_game_mode()


def test_volver_estando_en_modo_juego_no_toca_la_sesion(limpio):
    limpio.setattr(steamsetup, "gamescope_running", lambda: True)
    limpio.setattr(steamsetup, "session_tool", lambda: pytest.fail("no debe buscar la herramienta"))
    ok, msg = steamsetup.to_game_mode()
    assert not ok and "Ya estás" in msg
