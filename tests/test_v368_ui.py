"""v3.68 · Explorar de la app enseña una tarjeta por juego y, dentro, sus proyectos."""
import pytest

from test_temas_y_fuzz import H, ui, sin_efectos_reales, estado_limpio, run  # noqa: F401

pytest.importorskip("pygame")


def e(i, name, platform="Nintendo 64", tags=()):
    return {"id": i, "name": name, "platform": platform, "repo": f"u/{i}", "tags": list(tags), "notes": "", "folder": i}


def test_una_tarjeta_por_juego(ui, monkeypatch):
    from hub import agrupar
    monkeypatch.setattr(agrupar, "load_info", lambda: {"u/b": {"stars": 9, "release": "1"}})
    ui.entries = [e("a", "Zelda (Uno)"), e("b", "Zelda (Dos)"), e("c", "Crash", "PlayStation"), e("s", "Zelda (Solo)", tags=["solo-codigo"])]
    ui.inst = lambda x: {"installed": False, "version": ""}
    ui.filter, ui.query, ui._vis_c = "Todos", "", None
    vis = ui.visible_entries()
    assert [(v[0]["id"], v[0]["name"]) for v in vis] == [("b", "Zelda · 2 proyectos"), ("c", "Crash")]
    assert ui.entries[1]["name"] == "Zelda (Dos)"                          # el catálogo no se toca
    ui.query, ui._vis_c = "uno", None
    assert [v[0]["id"] for v in ui.visible_entries()] == ["a"]             # buscar un proyecto enseña el que casa
    ui.query, ui._vis_c = "", None
    ui.visible_entries()
    abierto = []
    ui.open_detail = abierto.append
    ui.open_card(vis[0][0])
    assert ui.modal["kind"] == "choice" and len(ui.modal["options"]) == 2
    ui.modal["options"][1][1]()
    assert abierto[-1]["name"] == "Zelda (Uno)"                            # se abre la ficha original
    ui.open_card(vis[1][0])
    assert abierto[-1]["id"] == "c"


def test_apartados_en_la_app(ui, monkeypatch):
    from hub import agrupar
    monkeypatch.setattr(agrupar, "load_info", lambda: {})
    got = {"a": "linux", "b": "none"}
    monkeypatch.setattr(agrupar, "download", lambda x, fetch=False: got.get(x["id"]))
    ui.entries = [e("a", "Zelda (Uno)"), e("b", "Zelda (Dos)"), e("c", "Zelda (Tres)")]
    ui.inst = lambda x: {"installed": False, "version": ""}
    ui.filter, ui.query, ui._vis_c = "Todos", "", None
    ui.open_card(ui.visible_entries()[0][0])
    labels = [o[0] for o in ui.modal["options"]]
    assert labels[0].startswith("RECOMENDADO · Uno") and "Linux" in labels[0]
    assert labels[1].startswith("SIN COMPROBAR · Tres") and labels[2] == "OTROS APARATOS Y MODS (1)…"
    ui.modal["options"][2][1]()
    assert ui.modal["options"][0][0].startswith("Dos")
