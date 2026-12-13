"""v3.58 · avisar al jugar de que hay cambios sin compilar."""
from test_temas_y_fuzz import H, ui, run, sin_efectos_reales, estado_limpio  # noqa: F401
from hub import srcbuild


def test_avisa_una_vez(ui, H, monkeypatch):
    e = ui.entries[0]
    monkeypatch.setattr(srcbuild, "news", lambda lid: 8)
    assert ui._ask_source(e, "x") and ui.modal["title"] == "Hay 8 cambios nuevos"
    labels = [o[0] for o in ui.modal["options"]]
    assert labels == ["JUGAR AHORA", "ACTUALIZAR Y COMPILAR"]
    ui.modal = None
    ui._src_asked.add("x")
    assert not ui._ask_source(e, "x")
    monkeypatch.setattr(srcbuild, "news", lambda lid: 0)
    assert not ui._ask_source(e, "y")
