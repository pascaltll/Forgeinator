"""v3.47 · Menú al mantener pulsado corto y ayudas que dicen lo que hacen."""
from _catui_helpers import make_ui, run


def test_menu_largo_corto():
    ui = make_ui()
    e = {"id": "x347", "name": "Juego", "platform": "PC", "repo": "a/b", "variants": []}
    ui.entries.append(e)
    real = ui.inst
    ui.inst = lambda x: dict(real(x), installed=True, version="v1", launcher_id="zz") if x is e else real(x)
    labs = [o[0] for o in ui._game_options(e)]
    assert labs == ["JUGAR", "ABRIR LA FICHA", "CONGELAR VERSIÓN", "BORRAR…"]


def test_x_no_reinstala_un_juego_instalado():
    ui = make_ui()
    e = {"id": "y347", "name": "Juego", "platform": "PC", "repo": "a/b", "variants": []}
    ui.entries.append(e)
    real = ui.inst
    ui.inst = lambda x: dict(real(x), installed=True, version="v1", launcher_id="zz") if x is e else real(x)
    ui.layout_bad = lambda i: ""
    ui.libs_for = lambda lid: []
    hechos = []
    ui.do_install = lambda x: hechos.append(x)
    ui.open_detail(e)
    ui.modal = None
    run(ui, 3)
    assert ui.detail_x is None
    ui.act("X")
    assert hechos == []
