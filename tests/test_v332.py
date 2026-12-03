"""v3.32 · Píxel como consola de 8 bits: ventanas de RPG escalonadas, cursor ▶ y fondo tramado."""
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pytest

pygame = pytest.importorskip("pygame")
from hub import pixel, themes_fam  # noqa: E402
from hub.themes import legacy  # noqa: E402


def test_todas_las_paletas_de_pixel_son_de_consola():
    for p in themes_fam.FAMILIES["pixel"]["pals"]:
        assert legacy.build("pixel", p[0])["PIXEL"]


def test_esquinas_escalonadas_y_cursor():
    s = pygame.Surface((40, 30))
    s.fill((0, 0, 0))
    pixel.stepped(s, (0, 0, 40, 30), (255, 0, 0), 4)
    assert s.get_at((1, 1))[:3] == (0, 0, 0) and s.get_at((5, 5))[:3] == (255, 0, 0)       # la esquina queda recortada
    s.fill((0, 0, 0))
    pixel.arrow(s, 20, 15, (255, 255, 255), 2)
    assert s.get_at((19, 15))[:3] == (255, 255, 255) and s.get_at((22, 15))[:3] == (0, 0, 0)


def test_tramado_con_pocas_tintas():
    pygame.display.init()
    d = pixel.dithered(64, 64, (0, 0, 40), (200, 200, 0), 4)
    assert d is pixel.dithered(64, 64, (0, 0, 40), (200, 200, 0), 4)
    tintas = {d.get_at((x, y))[:3] for x in range(0, 64, 2) for y in range(0, 64, 2)}
    assert 2 <= len(tintas) <= 4
