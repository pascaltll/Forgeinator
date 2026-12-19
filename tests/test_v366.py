"""v3.66 · Instalar un juego nuevo sin interfaz: cuándo se niega, elegir la copia y una instalación de punta a punta de mentira."""
import functools
import hashlib
import http.server
import threading
import time
import zipfile

import pytest

from hub import config, install, instalar, library, nuevo, roms, trabajos

NEED = {"needed": True, "discs": 1, "line": "x"}
LINUX = {"tag": "v1", "assets": [{"class": {"os": "linux"}}]}


def facts(**over):
    f = {"entry": {"id": "j", "repo": "u/j"}, "inf": {"installed": False}, "rel": LINUX, "need": NEED, "copy": "/x.z64", "occupied": False}
    return {**f, **over}


@pytest.mark.parametrize("over,why", [
    ({}, ""),
    ({"entry": None}, "no conozco"),
    ({"inf": {"installed": True}}, "ya está instalado"),
    ({"copy": ""}, "falta elegir tu copia"),
    ({"need": {"needed": True, "discs": 2, "line": ""}}, "varios discos"),
    ({"rel": {"tag": "v1", "assets": [], "win_assets": [1]}}, "solo trae versión de Windows"),
    ({"rel": {"tag": "v1", "assets": [{"class": {"os": "generic"}}]}}, "no publica un build para Linux"),
    ({"occupied": True}, "ya tiene archivos"),
])
def test_cuando_se_niega(over, why):
    r = nuevo.refusal(facts(**over), "v1")
    assert (why in r) if why else r == ""


@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    for name, value in (("DATA", tmp_path / "data"), ("LAUNCHER", tmp_path / "launcher"), ("GAMES_DIR", tmp_path / "Games")):
        monkeypatch.setattr(config, name, value)
    monkeypatch.setattr(config, "path", lambda k: tmp_path / k)
    monkeypatch.setattr(library, "LINKS", tmp_path / "data" / "links.json")
    monkeypatch.setattr(library, "_LINKS_C", [None, None, -1])
    (tmp_path / "data").mkdir()
    return tmp_path


def test_usar_copia_enlaza_sin_mover(sandbox, monkeypatch):
    rom = sandbox / "roms" / "juego.z64"
    rom.parent.mkdir()
    rom.write_bytes(b"R" * 64)
    good = {"id": "j", "name": "Juego", "platform": "Nintendo 64", "requires": {"sha1": [hashlib.sha1(b"R" * 64).hexdigest()]}}
    monkeypatch.setattr(nuevo.catalog, "load", lambda: [good])
    assert nuevo.use("j", str(rom)) == {"ok": True, "name": "juego.z64", "placed": False}
    assert rom.read_bytes() == b"R" * 64 and nuevo.linked_copy(good) == str(rom)
    good["requires"] = {"sha1": ["0" * 40]}
    assert nuevo.use("j", str(rom))["ok"] is False
    good["requires"] = {}
    assert nuevo.use("j", str(rom))["ask"] is True and nuevo.use("j", str(rom), True)["ok"] is True
    assert nuevo.use("j", str(sandbox / "no-esta"))["ok"] is False


@pytest.fixture
def server(tmp_path):
    web = tmp_path / "web"
    web.mkdir()
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(web))
    handler.log_message = lambda *a: None
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield web, f"http://127.0.0.1:{s.server_address[1]}"
    s.shutdown()


@pytest.mark.parametrize("steam", ["", "QAM Rail no responde"])
def test_instalar_nuevo_de_punta_a_punta(sandbox, server, steam):
    web, url = server
    with zipfile.ZipFile(web / "j.zip", "w") as z:
        z.writestr("juego", "#!/bin/sh\necho hola\n")
    e = {"id": "j", "name": "Juego", "repo": "u/j", "folder": "j", "platform": "PC"}
    rel = {"tag": "v1", "assets": [{"name": "j.zip", "url": url + "/j.zip", "sha256": hashlib.sha256((web / "j.zip").read_bytes()).hexdigest(), "class": {"os": "linux"}}]}
    added = []
    jobs = trabajos.Jobs(new_facts=lambda i, t: facts(entry=e, rel=rel, need={"needed": False, "discs": 1, "line": ""}, copy="", inf={"installed": False, "launcher_id": "j"}),
                         to_steam=lambda entry, lid: added.append(lid) or steam, publish=lambda: None, finish=instalar.finish)
    jid = jobs.start_new("j", "v1")
    for _ in range(400):
        st = next(x for x in jobs.list() if x["job"] == jid)
        if st["state"] in ("done", "error"):
            break
        time.sleep(0.05)
    assert st["state"] == "done", st
    assert (sandbox / "Games" / "j" / "juego").is_file() and added and st["title"] == "Juego"
    assert ("no se pudo añadir a Steam" in st["message"]) == bool(steam)
    assert install.installed_info(e)["installed"]


def test_solo_se_ofrecen_versiones_con_linux():
    s = [{"tag": "v3", "linux": 0, "windows": 1}, {"tag": "v2", "linux": 1, "published": "2026-01-02T00:00:00Z"}]
    assert nuevo.choices(s) == [{"tag": "v2", "date": "2026-01-02", "prerelease": False}]
