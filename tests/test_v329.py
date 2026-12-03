"""v3.29 · Cinco temas con identidad y Tinta como cuaderno a pluma."""
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pytest

pygame = pytest.importorskip("pygame")
from hub import sketch, themes_fam  # noqa: E402
from hub.themes import legacy  # noqa: E402


def test_quedan_cinco_y_los_retirados_no_se_pierden():
    assert themes_fam.ORDER == ("limpio", "tinta", "fosforo", "bloque", "pixel")
    for old, (fam, pal) in themes_fam.RETIRED.items():
        assert themes_fam.normalize(old) == (fam, pal)
        assert legacy.build(old)["FAMILY"] == fam
    assert legacy.normalize("aurora")[0] in themes_fam.ORDER


def test_la_foto_de_temas_coincide_con_las_familias():
    import hub.ui as u
    for f, fam in themes_fam.FAMILIES.items():
        for p in fam["pals"]:
            for bg in (None, "__no__", *fam["bgs"]):
                assert legacy.build(f, p[0], bg) == themes_fam.build(u._LEG, f, p[0], bg), (f, p[0], bg)


def test_tinta_es_un_cuaderno():
    for p in themes_fam.FAMILIES["tinta"]["pals"]:
        d = legacy.build("tinta", p[0])
        assert d["SKETCH"] and d["FONT"] == "journal" and not d.get("ORBS") and d["ANIM"] is None
    assert {legacy.build("tinta", p)["PAPER"] for p in ("crema", "azulpapel", "sepia")} == {"dots", "lines", "plain"}


def test_dibujo_a_mano_estable_y_en_cache():
    pygame.display.init()
    a, pad = sketch.outline(200, 80, (40, 40, 40), 2, seed=3)
    b, _ = sketch.outline(200, 80, (40, 40, 40), 2, seed=3)
    assert a is b and a.get_width() == 200 + 2 * pad                       # el mismo rectángulo tiembla siempre igual
    assert pygame.image.tobytes(a, "RGBA") != pygame.image.tobytes(sketch.outline(200, 80, (40, 40, 40), 2, seed=4)[0], "RGBA")
    p = sketch.paper(300, 200, (243, 238, 226), (42, 38, 33), "lines", margin=(200, 0, 0))
    assert p.get_size() == (300, 200) and p.get_at((0, 0))[:3] != (0, 0, 0)
    assert sketch.hatch(50, 30, (106, 63, 214)).get_at((25, 15)) is not None
    assert sketch.checkbox(20, (0, 0, 0), done=True).get_width() == 26
