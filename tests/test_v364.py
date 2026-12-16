"""v3.64 · Orden para QAM Rail y una instalación de punta a punta con un juego de mentira (descarga, comprueba, instala)."""
import functools
import hashlib
import http.server
import threading
import time
import zipfile

import pytest

from hub import config, instalar, service, trabajos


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


@pytest.mark.parametrize("good", [True, False])
def test_punta_a_punta(tmp_path, monkeypatch, server, good):
    web, url = server
    with zipfile.ZipFile(web / "j.zip", "w") as z:
        z.writestr("juego", "#!/bin/sh\necho v2\n")
        z.writestr("datos.txt", "v2")
    sha = hashlib.sha256((web / "j.zip").read_bytes()).hexdigest()
    game = tmp_path / "Games" / "j"
    game.mkdir(parents=True)
    (game / "juego").write_text("#!/bin/sh\necho v1\n")
    (game / "partida.sav").write_text("mi partida")
    for name, value in (("DATA", tmp_path / "data"), ("LAUNCHER", tmp_path / "launcher"), ("GAMES_DIR", tmp_path / "Games")):
        monkeypatch.setattr(config, name, value)
    monkeypatch.setattr(config, "path", lambda k: tmp_path / "descargas")
    e = {"id": "j", "name": "Juego", "repo": "u/j", "launcher_id": "lj", "folder": "j"}
    facts = {"entry": e, "inf": {"installed": True, "version": "v1", "launcher_id": "lj", "dir": str(game)},
             "rel": {"tag": "v2", "assets": [{"name": "j.zip", "url": url + "/j.zip", "sha256": sha if good else "0" * 64, "class": {"os": "linux"}}]},
             "compiled": False, "os": {}, "running": False, "busy": False}
    jobs = trabajos.Jobs(resolve=lambda lid, tag: facts, publish=lambda: None, finish=instalar.finish)
    jid = jobs.start("lj", "v2", True)
    for _ in range(400):
        st = next(x for x in jobs.list() if x["job"] == jid)
        if st["state"] in ("done", "error"):
            break
        time.sleep(0.05)
    if good:
        assert st["state"] == "done", st
        assert (game / "datos.txt").read_text() == "v2" and (game / "partida.sav").read_text() == "mi partida"
        assert (tmp_path / "Games" / "j.prev" / "juego").read_text().endswith("echo v1\n")
    else:
        assert st["state"] == "error", st
        assert not (game / "datos.txt").exists() and (game / "partida.sav").exists() and not (tmp_path / "Games" / "j.prev").exists()


def test_orden_reinicia_un_servicio_antiguo_solo_si_esta_libre(monkeypatch):
    calls, state = [], {"methods": [], "active": []}

    def call(method, params=None, start=True, **kw):
        calls.append(method)
        if method == "ping":
            return {"methods": state["methods"]}
        if method == "downloads.list":
            return state["active"]
        if method == "shutdown":
            state["methods"] = ["games.install"]
        return {"job": "g1"}
    monkeypatch.setattr(service, "call", call)
    monkeypatch.setattr(trabajos.time, "sleep", lambda s: None)
    assert trabajos.command(["install", "lj", "v2", "clean"]) == {"ok": True, "job": "g1"}
    assert "shutdown" in calls
    state.update(methods=[], active=[{"state": "active"}])
    calls.clear()
    r = trabajos.command(["install", "lj", "v2", "over"])
    assert r["ok"] is False and "ocupado" in r["error"] and "shutdown" not in calls


def test_orden_sin_servicio_no_lo_arranca_para_mirar(monkeypatch):
    def call(method, params=None, start=True, **kw):
        assert start is False
        raise service.ServiceError("sin_servicio", "no está en marcha")
    monkeypatch.setattr(service, "call", call)
    assert trabajos.command(["jobs"]) == {"ok": True, "jobs": []}
    assert trabajos.command(["otra"])["ok"] is False
