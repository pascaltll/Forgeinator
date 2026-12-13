"""v3.50 · Descargas dice el fallo en palabras normales."""
from hub.ui_downloads import plain_error


def test_fallo_en_palabras_normales():
    assert "cortó" in plain_error("Todos los intentos fallaron -> aria2c: speed |path")
    assert plain_error("HTTP 404 Not Found") == "El archivo ya no está en el servidor"
    assert plain_error("") == "Error"
