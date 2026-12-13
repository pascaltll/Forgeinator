"""v3.45 · La ficha es una sola pantalla: una frase y un botón principal; lo demás está en Ajustes del juego."""
from _catui_helpers import make_ui, run


def _abrir(req):
    ui = make_ui()
    e = {"id": "x345", "name": "Juego", "platform": "PlayStation" if req else "PC", "repo": "a/b", "variants": [], "requires": req}
    ui.entries.append(e)
    ui.open_detail(e)
    ui.modal = None
    run(ui, 3)
    return ui, {w.key for w in ui.widgets}


def test_sin_archivo_solo_pide_la_copia():
    ui, ks = _abrir({"note": "Necesitas tu disco."})
    assert {"choose", "more", "back"} <= ks
    assert not ks & {"install", "play", "mode_local", "mode_server", "rlib", "pick", "os_linux", "how_edit"}
    next(w for w in ui.widgets if w.key == "choose").cb()
    assert [o[0].split(" (")[0] for o in ui.modal["options"]] == ["Buscar en mi equipo", "Buscar en mi servidor", "Elegir el archivo a mano…"]


def test_sin_requisitos_ofrece_instalar():
    ui, ks = _abrir({})
    assert "install" in ks and not ks & {"choose", "play"}
