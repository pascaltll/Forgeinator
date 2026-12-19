"""v3.78 · `launcher_games` ignora las plantillas (archivos que empiezan por «_»), como dice la propia plantilla."""
from hub import config, install


def test_la_plantilla_no_es_un_juego(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "LAUNCHER", tmp_path)
    g = tmp_path / "games"
    g.mkdir()
    (g / "_template.toml").write_text('id = "mi-juego"\ninstall_dir = "~/Games/MiJuego"\n', encoding="utf-8")
    (g / "real.toml").write_text('id = "real"\ninstall_dir = "~/Games/Real"\n', encoding="utf-8")
    install._LG_CACHE.clear()
    assert [x["id"] for x in install.launcher_games()] == ["real"]
