"""v3.77 · Fuzz determinista: los lectores de datos externos nunca deben lanzar excepción ni salirse de la carpeta."""
import json
import os
import random
import sys
from pathlib import Path

import pytest

from hub import config, juegos, partidas
from test_v377_simulacion import entorno  # noqa: F401

RAROS = [None, 0, -1, 1.5, True, "", "x", "..", "../..", "/etc/passwd", "<dir>/../../etc", "~/../x", "<dir>/\x00x", "a" * 5000,
         [], {}, [None], [[]], {"a": 1}, ["<dir>/saves", 3, None], "<dir>/saves/\ud800", float("nan")]


def _basura(rng, prof=0):
    r = rng.random()
    if prof > 2 or r < .5:
        return rng.choice(RAROS)
    if r < .75:
        return [_basura(rng, prof + 1) for _ in range(rng.randint(0, 4))]
    return {rng.choice(["paths", "prefix", "exclude", "portable", "saves", "files", "id", "m", "size", "ok"]): _basura(rng, prof + 1) for _ in range(rng.randint(0, 5))}


def test_fichas_con_basura_no_lanzan(entorno):
    rng = random.Random(7)
    dest = entorno / "Games" / "j"
    dest.mkdir(parents=True)
    (dest / "saves").mkdir()
    (dest / "saves" / "a.sav").write_text("a")
    for _ in range(400):
        c = {"id": "j", "saves": _basura(rng)}
        try:
            partidas.expand(c.get("saves") if isinstance(c.get("saves"), dict) else c, dest)
            juegos.saves_of(_basura(rng), _basura(rng), None, _basura(rng), _basura(rng))
        except Exception as e:                                          # noqa: BLE001
            pytest.fail(f"lanzó {type(e).__name__}: {e} con {c!r}")


def test_meta_de_copia_manipulada_no_escapa(entorno):
    dest = entorno / "Games" / "j"
    (dest / "saves").mkdir(parents=True)
    (dest / "saves" / "a.sav").write_text("a")
    r = partidas.snapshot("j", dest, "manual") if partidas.card("j", dest) else None
    base = config.DATA / "partidas-previas" / "j" / "20260101-000000"
    (base / "f").mkdir(parents=True)
    (base / "f" / "x").write_text("PWNED")
    rng = random.Random(3)
    fuera = entorno / "fuera"
    fuera.mkdir()
    for i in range(300):
        files = [{"m": rng.choice(["<dir>/../../fuera/x", "/etc/cron.d/x", "<dir>/../fuera/x", "~/../../tmp/x", "<dir>//etc/x", str(fuera / "x"),
                                   _basura(rng)]), "size": 1, "sha": "x"} for _ in range(3)]
        (base / "meta.json").write_text(json.dumps({"id": "20260101-000000", "files": files}), encoding="utf-8")
        try:
            partidas.restore("j", dest, "20260101-000000")
        except Exception as e:                                          # noqa: BLE001
            pytest.fail(f"restore lanzó {type(e).__name__}: {e}")
    assert not (fuera / "x").exists() and not list(fuera.iterdir())


def test_meta_ilegible_o_truncada(entorno):
    dest = entorno / "Games" / "j"
    dest.mkdir(parents=True)
    base = config.DATA / "partidas-previas" / "j" / "20260101-000000"
    base.mkdir(parents=True)
    for contenido in ["", "{", "[]", "null", '{"files": 5}', '{"files": [1, "a", null]}', "\xff\xfe".encode("latin1").decode("latin1")]:
        (base / "meta.json").write_text(contenido, encoding="utf-8")
        partidas.list_snapshots("j")
        r = partidas.restore("j", dest, "20260101-000000")
        assert isinstance(r, dict) and "ok" in r


def test_libertycity_con_basura():
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gamefix"))
    for k in [k for k in sys.modules if k == "gamefix" or k.startswith("gamefix.")]:
        del sys.modules[k]
    from gamefix import mods
    rng = random.Random(11)
    for _ in range(300):
        d = _basura(rng)
        for datos in (d, {"result": d}, {"files": d, "items": d}, json.dumps(d)):
            try:
                out = mods.parse_libertycity(datos)
            except mods.ModsError:
                continue                                                # error controlado: la interfaz lo enseña
            except Exception as e:                                      # noqa: BLE001
                pytest.fail(f"parse_libertycity lanzó {type(e).__name__}: {e} con {datos!r}")
            assert isinstance(out, list)
    for t in [None, "", "\x00", "Grand Theft Auto" * 500, "gTa  ThEfT   aUtO   iii", "GRAND THEFT AUTO: SAN ANDREAS", "grand theft auto san andreas "]:
        try:
            mods.libertycity_game(t)
        except Exception as e:                                          # noqa: BLE001
            pytest.fail(f"libertycity_game lanzó {e} con {t!r}")


def test_ficha_de_gamefix_con_basura(tmp_path):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gamefix"))
    for k in [k for k in sys.modules if k == "gamefix" or k.startswith("gamefix.")]:
        del sys.modules[k]
    from gamefix import saves
    rng = random.Random(5)
    for _ in range(400):
        c = _basura(rng)
        try:
            saves.ficha_rules(c, str(tmp_path))
            saves.is_excluded(rng.choice(["a", "../b", "", "x/y/z", "ñ"]), _basura(rng) if isinstance(_basura(rng), list) else [])
        except Exception as e:                                          # noqa: BLE001
            pytest.fail(f"ficha_rules lanzó {type(e).__name__}: {e} con {c!r}")
