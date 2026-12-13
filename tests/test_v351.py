"""v3.51 · Avisar antes de lanzar cuando el disco es de otra versión."""
from hub import catalog, library

REQ = {"serials": ["SCES-00891", "SCES-00893"]}


def test_disco_de_otra_region(tmp_path):
    usa, pal, raro = tmp_path / "u.bin", tmp_path / "p.bin", tmp_path / "r.chd"
    usa.write_bytes(b"\0" * 100 + b"BOOT = cdrom:\\SLUS_010.29;1")
    pal.write_bytes(b"BOOT=cdrom:\\SCES_008.93;1")
    raro.write_bytes(b"comprimido")
    cue = tmp_path / "u.cue"
    cue.write_text('FILE "u.bin" BINARY\n')
    assert library.wrong_disc(usa, REQ) == library.wrong_disc(cue, REQ) == "SLUS-01029"
    assert library.wrong_disc(pal, REQ) == library.wrong_disc(raro, REQ) == library.wrong_disc(usa, {}) == ""


def test_hercules_pide_pal():
    e = {"repo": "obaidr1/hercules-recompiled"}
    catalog._apply_requirements(e)
    assert "SCES-00893" in e["requires"]["serials"] and e["requires"]["region"] == "PAL"
