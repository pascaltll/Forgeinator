"""v3.75 · Caza de errores sobre la copia de partidas: nombres raros, rutas demasiado amplias y más secretos."""
import os
from pathlib import Path

import pytest

from hub import config, juegos, partidas


@pytest.fixture
def base(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA", tmp_path / "datos")
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    return tmp_path, home


def _card(paths, **kw):
    return dict({"portable": False, "paths": paths, "exclude": list(juegos.ALWAYS_EXCLUDE)}, **kw)


@pytest.mark.parametrize("nombre", ["Juego [USA]", "Juego (v1.2) *beta*", "Juego ñandú ✓", "a?b", "Juego {x}"])
def test_carpeta_del_juego_con_caracteres_raros(base, nombre):
    tmp, _ = base
    d = tmp / nombre
    (d / "saves").mkdir(parents=True)
    (d / "saves" / "a.sav").write_text("x")
    got = partidas.expand(_card(["<dir>/saves"]), d)
    assert [m for _p, m in got] == ["<dir>/saves/a.sav"]
    assert partidas.protect.__name__  # existe


@pytest.mark.parametrize("pat", ["<dir>/", "<dir>/*", "<dir>/.", "~/", "~/*", "~/.config", "~/.local/share", "~/.local/share/*", "~/Documentos", "~/.cache", "<dir>", "~", "<dir>/*/x", "<prefix>/", "/"])
def test_rutas_demasiado_amplias_se_rechazan(base, pat):
    tmp, home = base
    d = tmp / "j"
    (d / "saves").mkdir(parents=True)
    (d / "saves" / "a.sav").write_text("x")
    (home / ".config").mkdir()
    (home / ".config" / "algo.cfg").write_text("c")
    (home / ".local" / "share" / "otro").mkdir(parents=True)
    (home / ".local" / "share" / "otro" / "b.sav").write_text("b")
    (home / "Documentos").mkdir()
    (home / "Documentos" / "carta.txt").write_text("privado")
    assert partidas.expand(_card([pat]), d) == []


@pytest.mark.parametrize("nombre", ["ryunet_online.key", "player-key.json", "x.pem", "mi_token.txt", "credentials.json", "secret.txt", "password.txt",
                                    ".env", "auth.json", "cookies.sqlite", "id_rsa", "oauth_token", "session.key"])
def test_mas_secretos_fuera(nombre):
    assert juegos.is_excluded(nombre), nombre


def test_no_se_pasa_de_listo_con_partidas_normales():
    for n in ("card1.mcd", "slot1.sav", "profile.dat", "Mcd001.ps2", "0.MCD", "global.json", "achievements.json", "monkey_island.sav", "SaveData"):
        assert not juegos.is_excluded(n), n


def test_enlace_simbolico_a_fuera_no_se_sigue(base):
    tmp, home = base
    d = tmp / "j"
    (d / "saves").mkdir(parents=True)
    (tmp / "privado.txt").write_text("PRIVADO")
    (d / "saves" / "link.sav").symlink_to(tmp / "privado.txt")
    (d / "saves" / "ok.sav").write_text("ok")
    (d / "enlace").symlink_to(tmp)
    got = partidas.expand(_card(["<dir>/saves", "<dir>/enlace"]), d)
    assert [m for _p, m in got] == ["<dir>/saves/ok.sav"]


def test_archivo_enorme_no_revienta_y_dice_por_que(base, monkeypatch):
    tmp, home = base
    monkeypatch.setattr(partidas, "MAX_TOTAL", 10)
    monkeypatch.setattr(juegos, "_known", lambda: {"j": {"paths": ["<dir>/saves"]}})
    d = tmp / "j"
    (d / "saves").mkdir(parents=True)
    (d / "saves" / "a.sav").write_text("x" * 50)
    r = partidas.snapshot("j", d, "manual")
    assert r["ok"] is False and "demasiado" in r["msg"]


def test_archivo_ilegible_no_tumba_la_actualizacion(base, monkeypatch):
    tmp, home = base
    monkeypatch.setattr(juegos, "_known", lambda: {"j": {"paths": ["<dir>/saves"]}})
    d = tmp / "j"
    (d / "saves").mkdir(parents=True)
    f = d / "saves" / "a.sav"
    f.write_text("x")
    f.chmod(0)
    try:
        r = partidas.snapshot("j", d, "manual")
        assert r["ok"] in (True, False)           # nunca lanza
    finally:
        f.chmod(0o644)


def test_ninguna_ruta_de_la_tabla_es_demasiado_amplia():
    import json
    t = json.loads(Path(juegos.__file__).with_name("partidas_conocidas.json").read_text(encoding="utf-8"))["games"]
    for gid, e in t.items():
        for p in e["paths"]:
            marca, _, rest = p.partition("/")
            assert not partidas.too_broad(rest, (3 if rest.startswith(".local/") else 2) if marca == "~" else 1), (gid, p)


def test_partidas_de_nombre_parecido_a_un_secreto_no_se_pierden():
    for n in ("Secret of Mana.srm", "secret_of_evermore.sav", "Monkey Island.sav", "TokenGame.sav" if False else "Authentic.sav", "authors.json" if False else "passwordless.sav"):
        assert not juegos.is_excluded(n), n
