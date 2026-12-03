"""v3.33 · Limpio editorial: serif, filetes finos, un solo acento y la pestaña elegida subrayada."""
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pytest

pygame = pytest.importorskip("pygame")
from hub import fonts, themes_fam  # noqa: E402
from hub.themes import legacy  # noqa: E402


def test_limpio_es_editorial():
    for p in themes_fam.FAMILIES["limpio"]["pals"]:
        d = legacy.build("limpio", p[0])
        assert d["EDIT"] and d["FONT"] == "editorial" and d["ANIM"] is None and not d.get("ORBS") and not d.get("GRAD")
    assert "inter" not in str(fonts.DL["editorial"]).lower()          # nada de la letra «por defecto»


@pytest.mark.ui
def test_superficie_es_un_filete_y_no_una_tarjeta():
    import hub.ui as H
    u = H.UI()
    u.set_look(theme="limpio", pal="claro", fx="glass")
    u.screen.fill(H.BG)
    u.rr(pygame.Rect(100, 100, 200, 100), H.PANEL)
    assert tuple(u.screen.get_at((150, 100)))[:3] == H.LINE              # filete arriba
    assert tuple(u.screen.get_at((150, 150)))[:3] != H.PANEL              # sin el blanco de tarjeta
    u.running = False
