"""v3.71 · Un recomp o port de consola pide tu copia aunque su ficha diga «PC» (p. ej. albw-native, de 3DS)."""
import json

from hub import agrupar, catalog, nuevo


def cargar(tmp_path, monkeypatch, cards, info):
    imp = tmp_path / "imports"
    imp.mkdir()
    (imp / "recomplauncher.json").write_text(json.dumps(cards))
    monkeypatch.setattr(catalog, "IMPORTS", imp)
    monkeypatch.setattr(catalog, "LOCAL", tmp_path / "no.json")
    monkeypatch.setattr(catalog, "SEED", tmp_path / "no-seed.json")
    monkeypatch.setattr(agrupar, "load_info", lambda: info)
    return {e["id"]: e for e in catalog.load()}


def c(i, notes="", platform="PC", **k):
    return {"id": i, "name": i, "repo": f"u/{i}", "platform": platform, "notes": notes, **k}


def test_la_consola_de_awesome_pide_copia(tmp_path, monkeypatch):
    by = cargar(tmp_path, monkeypatch, [c("albw"), c("libre")], {"u/albw": {"platform": "3DS"}, "u/libre": {"platform": "PC"}})
    assert by["albw"]["platform"] == "Nintendo 3DS" and nuevo.need_of(by["albw"])["needed"]
    assert by["libre"]["platform"] == "PC" and not nuevo.need_of(by["libre"])["needed"]


def test_un_recomp_sin_consola_tambien(tmp_path, monkeypatch):
    by = cargar(tmp_path, monkeypatch, [c("uno", "PC recomp of Algo"), c("dos"), c("juego-decomp"), c("tres", requires={"serials": ["X-1"]})],
                {"u/dos": {"type": "static-recomp"}})
    for i in ("uno", "dos", "juego-decomp"):
        assert nuevo.need_of(by[i])["needed"], i
        assert by[i]["platform"] == "PC"
    assert by["tres"]["requires"] == {"serials": ["X-1"]}                   # lo que ya pedía no se toca
