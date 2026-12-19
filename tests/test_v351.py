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


def test_lista_de_copias_con_veredicto(tmp_path, monkeypatch):
    from hub import config, copias
    monkeypatch.setattr(config, "DATA", tmp_path)
    d = tmp_path / "psx"
    d.mkdir()
    (d / "Hercules (USA).bin").write_bytes(b"BOOT = cdrom:\\SLUS_005.29;1")
    (d / "Hercules (USA).cue").write_text('FILE "Hercules (USA).bin" BINARY\n')
    (d / "IMAGE.ccd").write_text("[CloneCD]")
    (d / "copia.bin").write_bytes(b"BOOT=cdrom:\\SCES_008.93;1")
    (d / "Otro juego.bin").write_bytes(b"nada")
    e = {"id": "hercules-recompiled", "name": "Hercules Recompiled", "platform": "PlayStation", "requires": {"serials": ["SCES-00893"]}}
    index = [{"p": str(p), "plat": copias.roms.canon("PlayStation"), "size": 1, "mtime": 0} for p in d.iterdir()]
    rows = [(v, why, p.rsplit("/", 1)[-1]) for v, why, p in copias.collect(e, index)]
    assert rows[0] == ("si", "SCES-00893", "copia.bin")
    assert ("no", "SLUS-00529", "Hercules (USA).cue") in rows and ("no", "falta IMAGE.img", "IMAGE.ccd") in rows
    assert len(rows) == 3


def test_clonecd_viaja_completo(tmp_path, monkeypatch):
    import zipfile
    from hub import config, esde, formats
    monkeypatch.setattr(config, "DATA", tmp_path)
    monkeypatch.setattr(formats, "work_dir", lambda: tmp_path / "ex")
    z = tmp_path / "disco.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("D/IMAGE.ccd", "[CloneCD]")
        f.writestr("D/IMAGE.img", "BOOT=cdrom:\\SCES_008.93;1")
        f.writestr("D/IMAGE.sub", "s")
        f.writestr("D/IMAGE.cue", 'FILE "IMAGE.img" BINARY\n')
    main = formats.resolve(z, {})["path"]
    assert main.name == "IMAGE.cue" and library.match(main, {"serials": ["SCES-00893"]})["ok"]
    dest = esde.store(main, "psx", tmp_path / "roms", "move")
    assert sorted(x.name for x in dest.parent.iterdir()) == ["IMAGE.ccd", "IMAGE.cue", "IMAGE.img", "IMAGE.sub"]
    assert library.missing_part(dest.with_suffix(".ccd")) == ""
    assert formats._pick(["a.ccd", "a.img", "a.sub"], set()) == ["a.img", "a.ccd", "a.sub"]
