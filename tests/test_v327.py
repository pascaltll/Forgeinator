"""v3.27 · Al cambiar la carátula, las pantallas de inicio seguían dibujando la tarjeta anterior."""
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pytest

pygame = pytest.importorskip("pygame")
from hub import ui  # noqa: E402


def solid(color):
    s = pygame.Surface((40, 60), pygame.SRCALPHA)
    s.fill(color)
    return s


def test_la_tarjeta_cambia_cuando_cambia_la_caratula():
    pygame.display.init()
    pygame.display.set_mode((10, 10))
    u = ui.UI.__new__(ui.UI)
    u._tc, u.screen = {}, pygame.Surface((40, 60), pygame.SRCALPHA)
    e, r = {"id": "x", "name": "X"}, pygame.Rect(0, 0, 40, 60)
    current = [solid((255, 0, 0, 255))]
    u.cover = lambda entry, size: current[0]

    def pixel():
        u.screen.fill((0, 0, 0, 0))
        u._hl_art(e, r, rad=0)
        return tuple(u.screen.get_at((20, 30)))[:3]

    assert pixel() == (255, 0, 0)
    current[0] = solid((0, 0, 255, 255))      # carátula nueva
    assert pixel() == (0, 0, 255)
    assert len([k for k in u._tc if k[0] == "_hla"]) == 1      # se sustituye, no se acumula
