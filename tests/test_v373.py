"""v3.73 · La ficha compartida dice dónde están las partidas de cada juego (contrato con GameFix, rutas relativas)."""
from hub import install, juegos


def test_rutas_de_partidas_solo_lo_que_parece_partida():
    pre = ["saves/", "gamedata/", "textures/", "memcards", "bt3_settings.txt", "saves.bak/", "../fuera/saves", "/abs/saves/"]
    assert juegos.saves_of(pre, False) == {"portable": False, "paths": ["<dir>/saves", "<dir>/memcards"], "exclude": juegos.ALWAYS_EXCLUDE}


def test_modo_portatil_cuenta_config_y_data():
    assert juegos.saves_of(["config/", "data/", "cache/"], True) == {"portable": True, "paths": ["<dir>/config", "<dir>/data"], "exclude": juegos.ALWAYS_EXCLUDE}
    assert juegos.saves_of([], True) == {"portable": True, "paths": ["<dir>/config", "<dir>/data"], "exclude": juegos.ALWAYS_EXCLUDE}


def test_sin_partidas_conocidas_no_hay_campo():
    assert juegos.saves_of([], False) is None
    assert juegos.saves_of(["disc/", "textures/"], False) is None


def test_sin_rutas_absolutas_ni_de_tu_usuario():
    s = juegos.saves_of(["saves/", "/home/bazzite/x/saves"], False)
    assert all(p.startswith("<dir>/") and ".." not in p and "bazzite" not in p for p in s["paths"])


def test_la_ficha_lleva_saves_si_hay():
    games = [{"id": "a", "name": "Juego", "version": "v1", "installed": True, "repo": "", "appid": 5, "steam_name": "",
              "saves": {"portable": False, "paths": ["<dir>/saves"]}},
             {"id": "b", "name": "Otro", "version": "v1", "installed": True, "repo": "", "appid": 6, "steam_name": ""}]
    a, b = juegos.cards(games)
    assert a["saves"] == {"portable": False, "paths": ["<dir>/saves"]} and "saves" not in b


def test_lector_del_launcher_trae_preserve_y_portatil(tmp_path, monkeypatch):
    from hub import config
    (tmp_path / "games").mkdir()
    (tmp_path / "games" / "x.toml").write_text(
        'id = "x"\nname = "X"\ninstall_dir = "%s/x"\npreserve = ["saves/", "data/"]\n[run.env]\nXDG_CONFIG_HOME = "$INSTALL_DIR/config"\nXDG_DATA_HOME = "$INSTALL_DIR/data"\n' % tmp_path,
        encoding="utf-8")
    (tmp_path / "games" / "y.toml").write_text('id = "y"\nname = "Y"\ninstall_dir = "%s/y"\npreserve = []\n' % tmp_path, encoding="utf-8")
    monkeypatch.setattr(config, "LAUNCHER", tmp_path)
    install._LG_CACHE.clear()
    g = {r["id"]: r for r in install.launcher_games()}
    assert g["x"]["preserve"] == ["saves/", "data/"] and g["x"]["portable"] is True
    assert g["y"]["preserve"] == [] and g["y"]["portable"] is False
