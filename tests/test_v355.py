"""v3.55 · la copia que el juego rechaza."""
from hub import estado, rejected

LOG = "Extracting the game from /roms/Juego.iso ...\n  25 files\nThis is not the retail USA Ninja Gaiden Black (NTSC) this build was made from.\n"


def test_solo_si_nombra_el_archivo():
    assert rejected.find(LOG, "Juego.iso").startswith("This is not the retail")
    assert rejected.find(LOG, "Otro.iso") == ""
    assert rejected.find("Game directory: /x/Juego.iso\nunresolved imports\n", "Juego.iso") == ""


def test_queda_marcada_y_deja_de_estar_aceptada(tmp_path):
    iso = tmp_path / "Juego.iso"
    iso.write_bytes(b"x")
    estado.note_file("prueba-v355", str(iso), True, "elegido manualmente")
    estado._update("prueba-v355", lambda r: r["file"].__setitem__("t", 0))
    (tmp_path / "log.txt").write_text(LOG)
    said = rejected.why("prueba-v355", "prueba", str(iso), str(tmp_path))
    assert said.startswith(rejected.PREFIX) and "file" not in estado.get("prueba-v355")
