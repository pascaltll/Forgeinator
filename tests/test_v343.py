import zipfile

from hub import formats


def _zip(path, names):
    with zipfile.ZipFile(path, "w") as z:
        for n in names:
            z.writestr(n, b"x")
    return path


def test_formato_god_se_avisa(tmp_path):
    god = _zip(tmp_path / "a.zip", ["Juego GOD/5443000D/00005000/ABC.data/Data0000"])
    assert formats.problem(god) == formats.GOD_NOTE
    r = formats.resolve(god, {})
    assert r["path"] is None and r["note"] == formats.GOD_NOTE


def test_un_iso_normal_no_se_toca(tmp_path):
    assert formats.problem(_zip(tmp_path / "b.zip", ["Juego.iso"])) == ""
    assert formats.problem(tmp_path / "no-existe.zip") == ""
