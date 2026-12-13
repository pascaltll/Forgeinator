"""v3.50 · Descargas dice el fallo en palabras normales."""
from hub.ui_downloads import plain_error


def test_fallo_en_palabras_normales():
    assert "cortó" in plain_error("Todos los intentos fallaron -> aria2c: speed |path")
    assert plain_error("HTTP 404 Not Found") == "El archivo ya no está en el servidor"
    assert plain_error("") == "Error"


def test_pie_de_descargas_solo_lo_posible():
    from hub.ui_downloads import download_hints
    assert download_hints([], False) == [("LB/RB", "Pestañas")]
    assert download_hints([("QUITAR", 1)], True) == [("X", "Quitar"), ("Y", "Limpiar terminadas"), ("LB/RB", "Pestañas")]
    assert download_hints([("PAUSAR", 1), ("CANCELAR", 1)], False)[:2] == [("A", "Pausar"), ("X", "Cancelar")]


def test_versiones_del_mismo_juego():
    from hub.ui_homes import short_title, variant_of
    n = "Crash Team Racing (PS1) — Native beta 7.1"
    assert short_title(n) == "Crash Team Racing" and variant_of({"name": n}, "Crash Team Racing") == "Native beta 7.1"
    assert variant_of({"name": "Crash Team Racing", "platform": "PlayStation"}, "Crash Team Racing") == "PlayStation"
