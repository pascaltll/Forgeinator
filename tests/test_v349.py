"""v3.49 · Repaso en segundo plano y detección de que Steam ya abre el juego."""
import zlib

from hub import config, estado, fondo, library, steamlib


def test_steam_ya_lo_esta_abriendo(tmp_path):
    (tmp_path / "7").mkdir()
    (tmp_path / "7" / "cmdline").write_bytes(b"reaper\0SteamLaunch\0AppId=2957787096\0--\0x.sh\0")
    assert steamlib.launched(-1337180200, str(tmp_path))
    assert not steamlib.launched(295778709, str(tmp_path))


def test_verifica_lo_enlazado_sin_degradar(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA", tmp_path)
    monkeypatch.setattr(library, "LINKS", tmp_path / "links.json")
    import hashlib
    rom = tmp_path / "a.z64"
    rom.write_bytes(b"rom")
    library.link_set("a", rom)
    library.link_set("b", rom)
    sha = hashlib.sha1(b"rom").hexdigest()
    n = fondo.verify_links([{"id": "a", "requires": {"sha1": [sha]}}, {"id": "b", "requires": {"sha1": ["0" * 40]}}])
    assert n == 1 and estado.file_state("a", str(rom))[0] == "verificado" and estado.file_state("b", str(rom))[0] == "aceptado"


def test_nombre_del_juego_y_no_del_proyecto(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA", tmp_path)
    e = {"id": "hercules-recompiled", "name": "Hercules Recompiled"}
    assert fondo.titles(e, "Hercules")[0] == "Disney's Hercules: Action Game"
    fondo.remember(e["id"], "Otro nombre")
    assert fondo.titles(e, "Hercules")[0] == "Otro nombre"
    assert fondo.pick([{"name": "FIFA Street", "id": 1, "date": 1108000000}, {"name": "FIFA Street", "id": 2, "date": 1331600000}], "FIFA Street", 2012)["id"] == 2


def test_arte_solo_del_juego_exacto(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA", tmp_path)
    assert fondo.pick([{"name": "God of War III"}], "God of War") is None
    assert fondo.pick([{"name": "Quest 64 (1998)", "id": 1}], "Quest 64")["id"] == 1

    assert fondo.pick([{"name": "NFS", "id": 2012, "date": 2}, {"name": "NFS", "id": 2005, "date": 1}], "NFS")["id"] == 2005
    assert fondo.clean_title("ToyStory2") == "Toy Story 2" and fondo.clean_title("God of War II HD for Windows") == "God of War II"
    PNG = b"\x89PNG\r\n\x1a\n" + b"".join(len(d).to_bytes(4, "big") + t + d + zlib.crc32(t + d).to_bytes(4, "big") for t, d in ((b"IHDR", b"0"), (b"IEND", b"")))
    assert fondo.image_ext(PNG) == ".png" and fondo.image_ext(PNG[:-3]) == ""

    class Api:
        key = staticmethod(lambda: "k")
        search = staticmethod(lambda t: [{"id": 1, "name": "Quest 64"}])
        images = staticmethod(lambda k, g, limit=1: [{"url": "u"}])
        fetch = staticmethod(lambda url, dest: dest.write_bytes(PNG))

    d = tmp_path / "art"
    assert fondo.fill_art("q", "Quest 64", d, ["hero"], api=Api) == ["hero"]
    assert (d / "hero.png").is_file() and fondo.missing_art(d, [], 1) == ["portrait", "banner", "logo"]
    assert fondo.fill_art("q", "Quest 64", d, ["logo"], api=Api) == []      # no insiste hasta dentro de unos días
