"""v3.53 · SacredFire recibe la carpeta del juego solo."""
import struct

from hub import sacred


def _sfo(path, pairs):
    keys, data, idx = b"", b"", b""
    for k, v in pairs.items():
        val = v.encode() + b"\0"
        idx += struct.pack("<HHIII", len(keys), 0x0204, len(val), len(val), len(data))
        keys += k.encode() + b"\0"
        data += val
    kt = 20 + len(idx)
    path.write_bytes(b"\0PSF" + struct.pack("<IIII", 0x101, kt, kt + len(keys), len(pairs)) + idx + keys + data)


def test_anota_la_carpeta_una_vez(tmp_path, monkeypatch):
    g = tmp_path / "Games" / "viejo" / "CUSA13795"
    (g / "sce_sys").mkdir(parents=True)
    (g / "eboot.bin").write_bytes(b"x")
    _sfo(g / "sce_sys" / "param.sfo", {"APP_VER": "01.21", "TITLE_ID": "CUSA13795"})
    data = tmp_path / "data"
    data.mkdir()
    monkeypatch.setenv("BB_DATA_DIR", str(data))
    cmd = [str(tmp_path / "SacredFire-v0.9.8.AppImage")]
    places = [tmp_path / "Games"]
    (data / "launcher.ini").write_text("ui_language=es\ngame_dir=/ya/no/existe\n")
    assert sacred.prepare(cmd, places) == str(g)
    assert (data / "launcher.ini").read_text() == f"ui_language=es\ngame_dir={g}\n"
    assert sacred.prepare(cmd, places) == "" and sacred.prepare(["otro"], places) == ""
    _sfo(g / "sce_sys" / "param.sfo", {"APP_VER": "01.00", "TITLE_ID": "CUSA13795"})
    assert sacred.find(places) == ""


def test_forgeinator_reconoce_la_carpeta(monkeypatch):
    monkeypatch.setattr(sacred, "chosen", lambda: "/juego")
    sacred._seen[:] = [0.0, ""]
    assert sacred.folder_for({"repo": "Ryu7w7/OCTR-NitroFueled-PC"}) == "/juego"
    assert sacred.folder_for({"repo": "otro/port"}) == ""
