"""v3.63 · forgeinatord instala una versión concreta, sin interfaz."""
import json
import time
import types

import pytest

from hub import service, trabajos

E = {"id": "j", "name": "Juego", "repo": "u/j", "launcher_id": "lj"}
ASSET = {"name": "j.zip", "url": "https://x/j.zip", "sha256": "ab", "class": {"os": "linux"}}
OK = {"entry": E, "inf": {"installed": True, "version": "v1", "launcher_id": "lj", "dir": "/no/existe"}, "rel": {"tag": "v2", "assets": [ASSET]},
      "compiled": False, "os": {}, "running": False, "busy": False}


def why(**kw):
    return trabajos.refusal(dict(OK, **kw), "v2", True)


def test_se_niega_cuando_no_es_seguro():
    assert why() == ""
    assert "no conozco" in why(entry=None)
    assert "no está instalado" in why(inf=dict(OK["inf"], installed=False))
    assert "abierto" in why(running=True)
    assert "compilado" in why(compiled=True)
    assert "Windows" in why(os={"split": True, "active": "windows"})
    assert "descarga" in why(busy=True)
    assert "Linux" in why(rel={"tag": "v2", "assets": [], "win_assets": [ASSET]})
    assert "Linux" in why(rel={"tag": "v2", "assets": [dict(ASSET, **{"class": {"os": "windows"}})]})
    assert "no está" in why(rel={"tag": "v9", "assets": [ASSET]})
    assert "ya tienes" in why(inf=dict(OK["inf"], version="v2"))
    assert "limpia" in trabajos.refusal(OK, "v2", None)


class Fake:
    """Gestor de descargas que termina (o falla) en cuanto se le pregunta."""
    def __init__(self, end="done", **kw):
        self.end, self.added = end, []

    def add(self, url, dest, name="", sha256=None, meta=None):
        self.d = types.SimpleNamespace(id="d1", state="queued", progress=0.0, error="hash mal" if self.end == "error" else "", path="/d/j.zip", meta=meta)
        self.added.append((url, name, sha256, meta))
        return self.d

    def tick(self):
        self.d.state, self.d.progress = self.end, 1.0 if self.end == "done" else 0.4

    def shutdown(self):
        pass


def jobs(end="done", facts=OK, finish=None):
    done = []
    mgr = Fake(end)

    def fin(e, path, meta, cfg, lid_of, **kw):
        done.append((e["id"], path, meta["version"], meta["clean"], lid_of()))
        return {"dir": "/j"}, "Juego: instalado"
    j = trabajos.Jobs(resolve=lambda lid, tag: dict(facts), manager=lambda: mgr, finish=finish or fin, publish=lambda: done.append("ficha"),
                      wait=lambda s: mgr.tick())
    return j, mgr, done


def settle(j, jid):
    for _ in range(200):
        st = next(x for x in j.list() if x["job"] == jid)
        if st["state"] in ("done", "error"):
            return st
        time.sleep(0.01)
    raise AssertionError("no termina")


def test_descarga_verifica_e_instala():
    j, mgr, done = jobs()
    st = settle(j, j.start("lj", "v2", True))
    assert (st["state"], st["progress"], st["message"]) == ("done", 1.0, "Juego: instalado")
    assert mgr.added == [("https://x/j.zip", "j.zip", "ab", {"service": "j", "version": "v2", "asset": "j.zip", "title": "Juego", "clean": True})]
    assert done == [("j", "/d/j.zip", "v2", True, "lj"), "ficha"] and not j.busy()


def test_si_la_descarga_falla_no_se_instala():
    j, mgr, done = jobs(end="error")
    st = settle(j, j.start("lj", "v2", False))
    assert st["state"] == "error" and "hash mal" in st["message"] and done == []


def test_si_instalar_falla_lo_dice():
    def boom(*a, **k):
        raise ValueError("zip roto")
    j, mgr, done = jobs(finish=boom)
    st = settle(j, j.start("lj", "v2", True))
    assert st["state"] == "error" and "zip roto" in st["message"]


def test_rechazo_y_repetido():
    j, mgr, done = jobs(facts=dict(OK, running=True))
    with pytest.raises(ValueError, match="abierto"):
        j.start("lj", "v2", True)
    assert not mgr.added and j.list() == []


def test_el_servicio_ofrece_los_metodos():
    s = service.Service(queue=types.SimpleNamespace(), jobs=types.SimpleNamespace(start=lambda i, t, c: "g1" if c is True else None, list=lambda: [{"job": "g1"}]))
    assert s.handle({"method": "games.install", "params": {"id": "lj", "tag": "v2", "clean": True}}, None) == {"job": "g1"}
    assert s.handle({"method": "games.jobs"}, None) == [{"job": "g1"}]
    assert {"games.install", "games.jobs"} <= set(service.METHODS)
    with pytest.raises(ValueError):
        s.handle({"method": "games.install", "params": {"id": "../x", "tag": "v2"}}, None)


def test_detecta_el_juego_abierto(tmp_path):
    import subprocess
    p = subprocess.Popen(["sleep", "5"], cwd=tmp_path)
    try:
        assert trabajos.running(tmp_path) is True
    finally:
        p.kill()
        p.wait()
    assert trabajos.running(tmp_path) is False
