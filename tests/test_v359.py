"""v3.59 · Ficha compartida de juegos (juegos.json) para el selector de QAM Rail."""
import json

from hub import juegos


def test_nombre_limpio_separa_variante_y_proyecto():
    assert juegos.clean("Dragon Ball Z Budokai Tenkaichi 3 (Tenkaichi3Decomp) — USA original") == ("Dragon Ball Z Budokai Tenkaichi 3", "USA original", "decomp")
    assert juegos.clean("Dragon Ball GT: Final Bout (DB-Final-Bout-Recomp)") == ("Dragon Ball GT: Final Bout", "", "recomp")
    assert juegos.clean("Chaves Kart Recompiled") == ("Chaves Kart", "", "recomp")
    assert juegos.clean("God of War (2005)") == ("God of War (2005)", "", "")
    assert juegos.clean("God of War II (Gow2HD-Windows)") == ("God of War II", "", "windows")
    assert juegos.clean("Crash Team Racing (PS1) beta 7.1") == ("Crash Team Racing (PS1)", "beta 7.1", "")


def test_ficha_toma_la_variante_del_acceso_y_no_repite_appid():
    games = [{"id": "a", "name": "Juego X", "version": "v1", "installed": True, "repo": "u/x-decomp", "appid": -5, "steam_name": "Juego X — USA original"},
             {"id": "b", "name": "Juego X", "version": "v2", "installed": True, "repo": "u/x-decomp", "appid": -5, "steam_name": ""},
             {"id": "c", "name": "Sin instalar", "version": "", "installed": False, "repo": "", "appid": 7, "steam_name": ""}]
    cards = juegos.cards(games)
    assert len(cards) == 1
    c = cards[0]
    assert c["key"] == "forgeinator:a" and c["steam_appid"] == 4294967291
    assert (c["title"], c["variant"], c["kind"], c["installed_version"], c["state"]) == ("Juego X", "USA original", "decomp", "v1", "ready")


def test_publicar_escribe_solo_si_cambia(tmp_path):
    dst = tmp_path / "juegos.json"
    cards = [{"key": "forgeinator:a", "steam_appid": 1}]
    assert juegos.write(cards, dst) is True
    assert juegos.write(cards, dst) is False
    assert json.loads(dst.read_text(encoding="utf-8")) == {"v": 1, "channel": "dev", "games": cards}
    assert not list(tmp_path.glob("*.tmp"))
