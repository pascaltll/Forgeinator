"""v3.61 · Versiones en JSON para QAM Rail."""
from hub import versiones


def test_marca_la_instalada_y_las_nuevas():
    r = versiones.rows([{"tag": "v3", "published": "2026-12-01T10:00:00Z"}, {"tag": "v2"}, {"tag": "v1"}], "v2")
    assert [(x["tag"], x["installed"], x["newer"]) for x in r] == [("v3", False, True), ("v2", True, False), ("v1", False, False)]
    assert r[0]["date"] == "2026-12-01"


def test_instalada_desconocida_no_inventa_nuevas():
    assert not any(x["newer"] or x["installed"] for x in versiones.rows([{"tag": "v3"}], "compilada"))


def test_juego_desconocido():
    assert versiones.versions("no-existe-este-juego")["ok"] is False
