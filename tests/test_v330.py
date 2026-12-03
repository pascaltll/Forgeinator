"""v3.30 · Fósforo como terminal de tubo y «Modo ligero» en lugar de los tres niveles de efectos."""
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pytest

pygame = pytest.importorskip("pygame")
from hub import crt, themes_fam  # noqa: E402
from hub.themes import legacy  # noqa: E402


def test_fosforo_es_una_terminal():
    for p in themes_fam.FAMILIES["fosforo"]["pals"]:
        d = legacy.build("fosforo", p[0])
        assert d["TERM"] and d["RADK"] == 0.0 and d["FONT"] == "plexmono" and not d.get("ORBS")


def test_fondo_de_tubo_y_corchetes():
    pygame.display.init()
    s = crt.screen(320, 200, (3, 9, 5), (64, 255, 134))
    assert s is crt.screen(320, 200, (3, 9, 5), (64, 255, 134))
    centro, esquina = s.get_at((160, 100))[:3], s.get_at((2, 2))[:3]
    assert sum(centro) > sum(esquina), "el centro brilla y las esquinas se apagan"
    img, pad = crt.brackets(100, 40, (200, 255, 200), 12, 2)
    assert img.get_at((pad, pad))[3] == 255 and img.get_at((pad + 50, pad + 20))[3] == 0      # solo las esquinas


@pytest.mark.ui
def test_modo_ligero_alterna():
    import hub.ui as H
    u = H.UI.__new__(H.UI)
    u.cfg = {"fx": "balanced"}
    seen = []
    u.set_look = lambda fx=None, **k: (seen.append(fx), u.cfg.__setitem__("fx", fx))
    u.toast = lambda *a: None
    u.toggle_fx()
    u.toggle_fx()
    assert seen == ["perf", "glass"]
