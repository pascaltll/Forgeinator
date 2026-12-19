import subprocess
import zipfile

import pytest

from hub import formats


def test_sin_juego_no_deja_lo_extraido(tmp_path, monkeypatch):
    if not formats.sevenz():
        pytest.skip("sin 7z")
    work = tmp_path / "converted"
    work.mkdir()
    monkeypatch.setattr(formats, "work_dir", lambda: work)
    (tmp_path / "leeme.txt").write_text("x")
    arc = tmp_path / "vacio.7z"
    subprocess.run([formats.sevenz(), "a", str(arc), str(tmp_path / "leeme.txt")], check=True, capture_output=True)
    r = formats.resolve(arc, {})
    assert r["path"] is None and str(arc) in r["note"]
    assert arc.exists() and not (work / "vacio").exists()


def test_lo_que_ya_estaba_no_se_borra(tmp_path, monkeypatch):
    monkeypatch.setattr(formats, "work_dir", lambda: tmp_path)
    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "mio.sav").write_text("x")
    with zipfile.ZipFile(tmp_path / "a.zip", "w") as z:
        z.writestr("leeme.txt", "x")
    assert formats.resolve(tmp_path / "a.zip", {})["path"] is None
    assert (tmp_path / "a" / "mio.sav").exists()
