"""v3.36 · Carátulas sincronizadas entre Steam y Forgeinator (hub/steamart.py)."""
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from hub import qamlink, steamart  # noqa: E402

A = 3257310767


def _w(p: Path, data: bytes, t: float):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    os.utime(p, (t, t))


def _setup(tmp_path):
    grid, art = tmp_path / "grid", tmp_path / "juego" / "art"
    grid.mkdir()
    return grid, art, tmp_path / "estado.json", [("lid1", A, art)]


def test_cambio_en_steam_llega_a_forgeinator_y_aparta_la_anterior(tmp_path):
    grid, art, st, games = _setup(tmp_path)
    now = time.time()
    _w(art / "portrait.jpg", b"mia", now - 100)
    _w(grid / f"{A}p.png", b"steam", now)
    r = steamart.sync(games, st, [grid])
    assert r["pulled"] == [("lid1", "portrait")] and r["push"] == []
    assert (art / "portrait.png").read_bytes() == b"steam" and not (art / "portrait.jpg").exists()
    assert [f.read_bytes() for f in (art / ".steam-anterior").iterdir()] == [b"mia"]      # apartada, no borrada
    assert steamart.sync(games, st, [grid]) == {"pulled": [], "push": [], "errors": []}   # estable


def test_cambio_en_forgeinator_se_envia_y_el_eco_no_vuelve(tmp_path):
    grid, art, st, games = _setup(tmp_path)
    now = time.time()
    _w(grid / f"{A}_hero.png", b"vieja", now - 100)
    _w(art / "hero.png", b"vieja", now - 100)
    assert steamart.sync(games, st, [grid])["push"] == []                     # iguales: solo se anota
    _w(art / "hero.png", b"nueva", now)                                       # el usuario elige otra en Forgeinator
    assert steamart.sync(games, st, [grid])["push"] == ["lid1"]
    steamart.mark_pushed(st, [("lid1", art)])
    assert steamart.sync(games, st, [grid])["push"] == []                     # ya enviada: no se repite
    _w(grid / f"{A}_hero.png", b"nueva-recodificada", now + 5)                # Steam la guarda (eco del envío)
    r = steamart.sync(games, st, [grid])
    assert r == {"pulled": [], "push": [], "errors": []} and (art / "hero.png").read_bytes() == b"nueva"
    _w(grid / f"{A}_hero.png", b"de-steamgriddb", now + 50)                   # después, un cambio real en Steam sí llega
    assert steamart.sync(games, st, [grid])["pulled"] == [("lid1", "hero")]


def test_solo_en_un_lado_y_conflicto(tmp_path):
    grid, art, st, games = _setup(tmp_path)
    now = time.time()
    _w(art / "logo.png", b"solo-aqui", now)
    _w(grid / f"{A}_icon.png", b"solo-steam", now)
    r = steamart.sync(games, st, [grid])
    assert r["push"] == ["lid1"] and r["pulled"] == [("lid1", "icon")]
    _w(art / "banner.png", b"aqui", now + 10)                                 # cambian los dos: gana el más reciente
    _w(grid / f"{A}.png", b"steam", now + 20)
    assert ("lid1", "banner") in steamart.sync(games, st, [grid])["pulled"]


def test_sin_appid_no_toca_nada(tmp_path):
    grid, art, st, _g = _setup(tmp_path)
    assert steamart.sync([("x", None, art)], st, [grid]) == {"pulled": [], "push": [], "errors": []}


def test_la_peticion_lleva_la_coleccion(tmp_path):
    exe = tmp_path / "j.sh"
    exe.write_text("#!/bin/sh\n")
    assert qamlink.game_request("l", "Juego", str(exe))["collection"] == "Forgeinator"
    assert qamlink.game_request("l", "Juego", str(exe), collection="")["collection"] == ""
