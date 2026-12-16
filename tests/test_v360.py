"""v3.60 · Versión nueva en la ficha y petición «abre este juego» desde QAM Rail."""
import json

from hub import juegos

GAME = {"id": "a", "name": "Juego", "version": "v1", "installed": True, "repo": "u/x", "appid": 1, "steam_name": ""}


def test_version_disponible_solo_si_cambia():
    assert juegos.cards([dict(GAME, available="v2")])[0]["available_version"] == "v2"
    assert juegos.cards([dict(GAME, available="v1")])[0]["available_version"] == ""
    assert juegos.cards([GAME])[0]["available_version"] == ""


def test_sin_datos_nuevos_se_conserva_el_aviso_hasta_actualizar(tmp_path):
    dst = tmp_path / "juegos.json"
    juegos.write(juegos.cards([dict(GAME, available="v2")]), dst)
    assert juegos.previous(dst) == {"forgeinator:a": ("v1", "v2")}
    assert juegos.keep([GAME], juegos.previous(dst))[0]["available"] == "v2"
    assert "available" not in juegos.keep([dict(GAME, version="v2")], juegos.previous(dst))[0]
    assert json.loads(dst.read_text(encoding="utf-8"))["channel"] in ("dev", "stable")


def test_peticion_se_usa_una_vez_y_caduca(tmp_path):
    f = tmp_path / "abrir.json"
    assert juegos.take_request(100.0, f) is None
    f.write_text(json.dumps({"v": 1, "key": "forgeinator:a", "t": 90}), encoding="utf-8")
    assert juegos.take_request(100.0, f) == "a"
    assert not f.exists()
    for bad in ('{"v":1,"key":"forgeinator:a","t":1}', "{", '{"v":2}'):
        f.write_text(bad, encoding="utf-8")
        assert juegos.take_request(1000.0, f) is None and not f.exists()
