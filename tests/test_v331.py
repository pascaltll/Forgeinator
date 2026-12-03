"""v3.31 · Bloque como cartel brutalista: tinta plana, bordes gruesos, sombras duras y títulos en mayúsculas."""
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pytest

pygame = pytest.importorskip("pygame")
from hub import themes_fam  # noqa: E402
from hub.themes import legacy  # noqa: E402


def test_bloque_es_un_cartel():
    for p in themes_fam.FAMILIES["bloque"]["pals"]:
        d = legacy.build("bloque", p[0])
        assert d["BRUT"] and d["FONT"] == "brut" and d["RADK"] == 0.0 and d["ANIM"] is None and not d.get("ORBS")


@pytest.mark.ui
def test_sombra_dura_y_titulo_en_mayusculas():
    import hub.ui as H
    u = H.UI()
    u.set_look(theme="bloque", pal="amarillo", fx="glass")
    u.screen.fill(H.BG)
    u.rr(pygame.Rect(100, 100, 200, 100), H.PANEL)
    d = u.n(7)
    assert tuple(u.screen.get_at((300 + d - 2, 200 + d - 2)))[:3] == H.LINE, "sombra negra desplazada, sin difuminar"
    assert tuple(u.screen.get_at((150, 150)))[:3] == H.PANEL
    r = u.text("Tus juegos", 10, 10, 40, H.TXT, True)
    assert r.w > u.font(40, True).size("Tus juegos")[0] - 2      # se escribe «TUS JUEGOS», más ancho
    u.running = False
