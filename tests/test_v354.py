"""v3.54 · datos dentro del proyecto y enlaces duros."""
import os

from hub import library, ready


def test_datos_dentro_del_proyecto(tmp_path):
    assert ready.scan(tmp_path) == ""
    (tmp_path / "userdata/game").mkdir(parents=True)
    (tmp_path / "userdata/game/default.xbe").write_bytes(b"x")
    assert ready.scan(tmp_path) == str(tmp_path / "userdata/game")


def test_enlace_duro_y_cambio_de_copia(tmp_path):
    a, b, d = tmp_path / "a.iso", tmp_path / "b.iso", tmp_path / "juego"
    a.write_bytes(b"a")
    b.write_bytes(b"b")
    d.mkdir()
    t = library.place_default({"requires": {}}, str(a), str(d))
    assert not t.is_symlink() and os.path.samefile(t, a)
    assert library.relink(str(d), str(a), str(b)) == 1
    assert os.path.samefile(t, b) and a.read_bytes() == b"a"


def test_no_quita_un_archivo_unico(tmp_path):
    a, d = tmp_path / "a.iso", tmp_path / "juego"
    a.write_bytes(b"a")
    d.mkdir()
    (d / "a.iso").write_bytes(b"mio")
    library.place_default({"requires": {}}, str(a), str(d))
    assert (d / "a.iso").read_bytes() == b"mio"


def test_un_simbolico_viejo_pasa_a_duro(tmp_path):
    a, d = tmp_path / "a.iso", tmp_path / "juego"
    a.write_bytes(b"a")
    d.mkdir()
    (d / "a.iso").symlink_to(a)
    library.place_default({"requires": {}}, str(a), str(d))
    assert not (d / "a.iso").is_symlink() and os.path.samefile(d / "a.iso", a)


def test_la_misma_copia_sale_una_vez(tmp_path):
    a = tmp_path / "a.iso"
    a.write_bytes(b"a")
    os.link(a, tmp_path / "b.iso")
    from hub import copias
    assert copias._once([str(a), str(tmp_path / "b.iso")]) == [str(a)]
