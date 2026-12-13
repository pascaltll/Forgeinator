"""v3.48 · Estado del archivo y telón del arranque."""
import types

from hub import config, estado, telon


def test_estados_del_archivo(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA", tmp_path)
    iso = tmp_path / "juego.iso"
    iso.write_bytes(b"abc")
    assert estado.file_state("j", None)[0] == "falta"
    assert estado.file_state("j", None, proven=True)[0] == "funciona"
    estado.note_file("j", iso, False, "no coincide")
    assert estado.file_state("j", None)[0] == "rechazado"
    estado.note_file("j", iso, True, "elegido manualmente")
    assert estado.file_state("j", str(iso))[0] == "aceptado" and estado.get("j")["rejected"] == {}
    estado.note_file("j", iso, True, "hash")
    assert estado.file_state("j", str(iso))[0] == "verificado"
    iso.write_bytes(b"otra cosa")
    assert estado.file_state("j", str(iso))[0] == "cambiado"
    iso.unlink()
    assert estado.file_state("j", str(iso))[0] == "falta"


def test_compilado_y_arte(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA", tmp_path)
    assert estado.built("j") == ""
    estado.note_build("j", "/roms/juego.iso")
    assert estado.built("j") == "Compilado con juego.iso"
    assert estado.art_state(1, [], lambda g, a, k: True) == "completo"
    assert estado.art_state(1, [], lambda g, a, k: k != "logo") == "faltan: logo"


def test_telon_se_pone_y_se_quita():
    calls = []

    def run(argv, **k):
        calls.append(argv)
        out = "55\n" if argv[0] == "xdotool" else "STEAM_GAME(CARDINAL) = 123\n"
        return types.SimpleNamespace(stdout=out)

    token = telon.put(pid=1, run=run)
    assert token == {"55": "123"} and calls[-1][-1] == "769"
    telon.drop(token, run=run)
    assert calls[-1][-1] == "123"
