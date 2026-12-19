"""v3.70 · Sin repetidos (repos mudados y copias) y lo que tú muevas a «otros» se respeta."""
from hub import agrupar, explorar


def e(i, name, repo=None):
    return {"id": i, "name": name, "platform": "Nintendo 64", "repo": repo or f"u/{i}", "tags": [], "notes": "", "folder": i}


def no(_):
    return {"installed": False}


def test_un_repositorio_mudado_sale_una_vez():
    a, b = e("a", "Zelda (Ship)", "nuevo/ship"), e("b", "nuevo/ship viejo", "viejo/ship")
    rel = {"viejo/ship": ("1.0", "nuevo/ship"), "nuevo/ship": ("1.0", "nuevo/ship")}
    kept, copies = agrupar.unique([b, a], {"nuevo/ship": {"stars": 5}}, no, lambda x: rel[x["repo"]])
    assert [x["id"] for x in kept] == ["a"] and copies == set()
    assert [x["id"] for x in agrupar.unique([b, a], {}, lambda x: {"installed": x["id"] == "b"}, lambda x: rel[x["repo"]])[0]] == ["b"]


def test_copias_con_el_mismo_nombre_y_version_se_pliegan():
    cards = [e("a", "Zelda (NX2navi)"), e("b", "Zelda (NX2navi)"), e("c", "Zelda (Otro)"), e("d", "Zelda (NX2navi)")]
    tags = {"a": "v1", "b": "v1", "c": "v1", "d": "v2"}
    kept, copies = agrupar.unique(cards, {"u/b": {"stars": 9}}, no, lambda x: (tags[x["id"]], x["repo"]))
    assert len(kept) == 4 and copies == {"a"}                           # queda a la vista la de más estrellas
    assert agrupar.unique(cards, {}, no, lambda x: ("", x["repo"]))[1] == set()   # sin versión no se adivina


def test_lo_que_muevas_se_guarda(tmp_path, monkeypatch):
    monkeypatch.setattr(agrupar, "MARKS", tmp_path / "m.json")
    assert agrupar.marks() == {}
    agrupar.mark("U/A", "otros")
    agrupar.mark("u/b", "juego")
    assert agrupar.marks() == {"u/a": "otros", "u/b": "juego"}
    agrupar.mark("u/a", "")
    assert agrupar.marks() == {"u/b": "juego"}


def test_lo_movido_manda_sobre_el_nombre():
    cards = [e("a", "Zelda (Ayuda)"), e("b", "Zelda (Android)")]
    s = dict(agrupar.sections(cards, {}, no, lambda x: "linux", moved={"u/a": "otros", "u/b": "juego"}))
    assert [x["id"] for x in s["recomendado"]] == ["b"] and [x["id"] for x in s["otros"]] == ["a"]


def test_forge_mueve_y_devuelve(tmp_path, monkeypatch):
    monkeypatch.setattr(agrupar, "MARKS", tmp_path / "m.json")
    monkeypatch.setattr(agrupar, "check", lambda m, **k: {x["id"]: "linux" for x in m})
    monkeypatch.setattr(agrupar, "cached", lambda x: ("", x["repo"]))
    games = [e("a", "Zelda (Uno)"), e("b", "Zelda (Dos)")]
    assert explorar.move(games, "a", "otros")["ok"]
    r = explorar.ports(games, no, "b", {})
    assert [(s["key"], [p["id"] for p in s["items"]]) for s in r["sections"]] == [("recomendado", ["b"]), ("otros", ["a"])]
    assert explorar.move(games, "zz", "otros")["ok"] is False and explorar.move(games, "a", "borrar")["ok"] is False
