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


def test_el_selector_contesta_solo_con_el_disco(tmp_path):
    import importlib.machinery
    import importlib.util
    from pathlib import Path
    src = Path(__file__).resolve().parent.parent / "hub" / "selector" / "zenity"
    loader = importlib.machinery.SourceFileLoader("selector", str(src))
    z = importlib.util.module_from_spec(importlib.util.spec_from_loader("selector", loader))
    loader.exec_module(z)
    cue, bin_ = tmp_path / "a.cue", tmp_path / "a.bin"
    cue.write_text("x")
    bin_.write_text("x")
    open_ = ["--file-selection", "--file-filter=Disco | *.[cC][uU][eE] *.[bB][iI][nN]"]
    assert z.choose(open_, str(bin_)) == str(cue)
    assert z.choose(open_ + ["--title=Select BIOS"], str(bin_)) == ""
    assert z.choose(["--file-selection", "--save"], str(cue)) == ""
    assert z.choose(["--file-selection", "--file-filter=Mods | *.zip"], str(cue)) == ""
    assert z.choose(["--version"], str(cue)) == ""


def test_disco_incompleto(tmp_path):
    ccd = tmp_path / "IMAGE.ccd"
    ccd.write_text("[CloneCD]")
    assert library.missing_part(ccd) == "IMAGE.img"
    (tmp_path / "IMAGE.img").write_text("x")
    assert library.missing_part(ccd) == ""
    cue = tmp_path / "a.cue"
    cue.write_text('FILE "a.bin" BINARY\n')
    assert library.missing_part(cue) == "a.bin"
    (tmp_path / "game").mkdir()
    (tmp_path / "game" / "a.bin").symlink_to(tmp_path / "viejo.bin")
    assert library.relink(tmp_path / "game", tmp_path / "viejo.bin", ccd) == 0
