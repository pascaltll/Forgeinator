"""v3.52 · Una sola pantalla para la copia del juego."""
from hub import copias


def test_lo_que_pide_en_una_linea():
    assert copias.need_line({"serials": ["SCES-00891", "SCES-00892", "SCES-00893", "SCES-00895"], "region": "PAL"}) == "Disco (PAL): SCES-00891 a SCES-00895"
    assert copias.need_line({"formats": [".z64"]}) == "Un archivo .z64"
    assert copias.need_line({}).startswith("Sin datos")


def test_por_que_no_sirve_la_enlazada(tmp_path):
    ccd = tmp_path / "IMAGE.ccd"
    ccd.write_text("[CloneCD]")
    assert copias.problem(ccd, {}) == "Falta «IMAGE.img»"
    usa = tmp_path / "u.bin"
    usa.write_bytes(b"BOOT=cdrom:\\SLUS_005.29;1")
    assert copias.problem(usa, {"serials": ["SCES-00893"]}) == "Es SLUS-00529, otra versión"
    assert copias.problem(usa, {}) == "" and copias.problem(None, {}) == ""
