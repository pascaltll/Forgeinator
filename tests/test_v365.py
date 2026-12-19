"""v3.65 · Explorar sin interfaz: recuentos, orden, búsqueda y páginas."""
from hub import explorar


def e(i, name, platform="Nintendo 64", tags=()):
    return {"id": i, "name": name, "platform": platform, "repo": f"u/{i}", "tags": list(tags), "notes": ""}


GAMES = [e("a", "Zelda"), e("b", "Banjo"), e("c", "Solo", tags=["solo-codigo"]), e("d", "Crash", "PlayStation"), e("x", "Propio", tags=["solo-codigo"])]


def info(g):
    return {"installed": g["id"] in ("a", "x"), "launcher_id": "l" + g["id"], "version": "v1"}


def test_recuentos():
    r = explorar.cats(GAMES, info)
    assert (r["total"], r["installed"]) == (4, 2)
    assert r["platforms"] == [{"name": "Nintendo 64", "n": 3}, {"name": "PlayStation", "n": 1}]


def test_instalados_primero_y_busqueda():
    r = explorar.listing(GAMES, info, "Nintendo 64")
    assert [i["name"] for i in r["items"]] == ["Propio", "Zelda", "Banjo"]
    assert r["items"][0]["lid"] == "lx" and r["items"][2] == {**r["items"][2], "installed": False, "lid": "", "version": ""}
    assert [i["name"] for i in explorar.listing(GAMES, info, "Todos", 0, "cra")["items"]] == ["Crash"]
    assert [i["name"] for i in explorar.listing(GAMES, info, "Instalados")["items"]] == ["Propio", "Zelda"]


def test_paginas():
    many = [e(f"g{n:03}", f"Juego {n:03}") for n in range(130)]
    r = explorar.listing(many, lambda g: {"installed": False}, "Todos", 120)
    assert r["total"] == 130 and len(r["items"]) == 10


def test_orden_no_valida():
    assert explorar.main(["list", "Todos", "x"])["ok"] is False
