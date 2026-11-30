"""v3.27 · «Añadir todos aquí»: cuenta nuevos y actualizados, y avisa si QAM Rail es antiguo."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from hub import qamlink  # noqa: E402


def test_add_all(monkeypatch):
    monkeypatch.setattr(qamlink, "ping", lambda: {"ok": True, "ops": [qamlink.OP_ADD]})
    answers = iter([{"ok": True, "appid": 1, "created": True}, {"ok": True, "appid": 2, "created": False}, {"ok": False, "error": "juego"}])
    monkeypatch.setattr(qamlink, "add_shortcut", lambda g: next(answers))
    seen = []
    r = qamlink.add_all([(x, {"name": x}) for x in "abc"], lambda i, n, name: seen.append((i, n, name)))
    assert (r["ok"], r["created"], r["updated"], r["appids"]) == (True, 1, 1, {"a": 1, "b": 2})
    assert r["failed"] == [("c", "juego")] and seen[-1] == (3, 3, "c")


def test_qam_antiguo(monkeypatch):
    monkeypatch.setattr(qamlink, "ping", lambda: {"ok": True, "ops": [qamlink.OP_RUN], "version": "0.54.2"})
    monkeypatch.setattr(qamlink, "add_shortcut", lambda g: (_ for _ in ()).throw(AssertionError("no debe pedir nada")))
    r = qamlink.add_all([("a", {"name": "a"})])
    assert not r["ok"] and "0.54.3" in r["error"]
