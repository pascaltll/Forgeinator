"""v3.75 · Copia de las partidas ANTES de actualizar un juego, y sus rutas declaradas no se pisan."""
import json
import os
import zipfile
from pathlib import Path

import pytest

from hub import config, install, juegos, osver, partidas

ELF = b"\x7fELF"


def _zip(path: Path, files: dict):
    with zipfile.ZipFile(path, "w") as z:
        for n, data in files.items():
            zi = zipfile.ZipInfo(n)
            zi.external_attr = (0o755 if data.startswith(b"\x7fELF") else 0o644) << 16
            z.writestr(zi, data)


@pytest.fixture
def mundo(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "GAMES_DIR", tmp_path / "Games")
    monkeypatch.setattr(config, "LAUNCHER", tmp_path / "launcher")
    monkeypatch.setattr(config, "DATA", tmp_path / "datos")
    (tmp_path / "launcher" / "games").mkdir(parents=True)
    home = tmp_path / "home"
    (home / ".config" / "X" / "saves").mkdir(parents=True)
    (home / ".config" / "X" / "saves" / "s1.sav").write_text("home-1")
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: home))
    monkeypatch.setattr(juegos, "_known", lambda: {"j": {"paths": ["<dir>/data/save", "~/.config/X/saves"], "exclude": ["mods"]}})
    install._LG_CACHE.clear()
    d = tmp_path / "Games" / "j"
    (d / "data" / "save").mkdir(parents=True)
    (d / "Game").write_bytes(ELF + b"old")
    (d / "data" / "save" / "card1.mcd").write_text("tarjeta-1")
    (d / "data" / "save" / "ryunet_online.key").write_text("SECRETO")
    (d / "data" / "save" / "cache").mkdir()
    (d / "data" / "save" / "cache" / "x.bin").write_text("c")
    (d / "data" / "otro.txt").write_text("no es partida")
    (tmp_path / "launcher" / "games" / "j.toml").write_text('id = "j"\nname = "J"\ninstall_dir = "%s"\npreserve = []\n' % d, encoding="utf-8")
    return {"d": d, "home": home, "tmp": tmp_path}


def test_se_copia_solo_lo_declarado_y_sin_secretos(mundo):
    r = partidas.snapshot("j", mundo["d"], "manual")
    assert r["ok"] and r["files"] == 2
    meta = json.loads((config.DATA / "partidas-previas" / "j" / r["id"] / "meta.json").read_text())
    marks = sorted(f["m"] for f in meta["files"])
    assert marks == ["<dir>/data/save/card1.mcd", "~/.config/X/saves/s1.sav"]
    blob = b"".join(p.read_bytes() for p in (config.DATA / "partidas-previas" / "j").rglob("*") if p.is_file())
    assert b"SECRETO" not in blob


def test_sin_cambios_no_repite(mundo):
    a = partidas.snapshot("j", mundo["d"], "manual")
    b = partidas.snapshot("j", mundo["d"], "antes-de-actualizar")
    assert b["ok"] and b.get("same") and b["id"] == a["id"] and len(partidas.list_snapshots("j")) == 1


def test_guarda_solo_las_cinco_ultimas(mundo):
    for i in range(7):
        (mundo["d"] / "data" / "save" / "card1.mcd").write_text("v%d" % i)
        assert partidas.snapshot("j", mundo["d"], "manual", stamp="2026010%d-000000" % (i + 1))["ok"]
    ids = [s["id"] for s in partidas.list_snapshots("j")]
    assert len(ids) == 5 and ids[0] == "20260107-000000" and "20260101-000000" not in ids


def test_sin_partidas_no_hay_copia(mundo):
    import shutil
    shutil.rmtree(mundo["d"] / "data" / "save")
    shutil.rmtree(mundo["home"] / ".config" / "X")
    r = partidas.snapshot("j", mundo["d"], "manual")
    assert r["ok"] is False and r.get("empty") and not partidas.list_snapshots("j")


def test_restaurar_devuelve_los_archivos_y_guarda_lo_de_ahora(mundo):
    r = partidas.snapshot("j", mundo["d"], "manual", stamp="20260101-000000")
    (mundo["d"] / "data" / "save" / "card1.mcd").write_text("ESTROPEADA")
    (mundo["home"] / ".config" / "X" / "saves" / "s1.sav").unlink()
    out = partidas.restore("j", mundo["d"], r["id"])
    assert out["ok"] and out["restored"] == 2
    assert (mundo["d"] / "data" / "save" / "card1.mcd").read_text() == "tarjeta-1"
    assert (mundo["home"] / ".config" / "X" / "saves" / "s1.sav").read_text() == "home-1"
    assert (mundo["d"] / "data" / "save" / "ryunet_online.key").read_text() == "SECRETO"          # lo excluido no se toca
    assert [s["reason"] for s in partidas.list_snapshots("j")][0] == "antes-de-restaurar"


def test_restaurar_no_escribe_fuera(mundo):
    r = partidas.snapshot("j", mundo["d"], "manual", stamp="20260101-000000")
    p = config.DATA / "partidas-previas" / "j" / r["id"] / "meta.json"
    m = json.loads(p.read_text())
    m["files"].append({"m": "<dir>/../../evil.txt", "size": 1})
    m["files"].append({"m": "/etc/passwd", "size": 1})
    p.write_text(json.dumps(m))
    out = partidas.restore("j", mundo["d"], r["id"])
    assert out["ok"] and not (mundo["tmp"] / "evil.txt").exists() and out["restored"] == 2


def test_rutas_protegidas_dentro_de_la_carpeta(mundo):
    assert partidas.protect("j", mundo["d"]) == ["data/save"]


def test_apply_update_no_pisa_las_rutas_protegidas(mundo):
    z = mundo["tmp"] / "r.zip"
    _zip(z, {"Game": ELF + b"new", "data/save/card1.mcd": b"PISADA", "data/save/nueva.mcd": b"nueva", "data/otro.txt": b"nuevo"})
    r = install.apply_update(z, mundo["d"], protect=["data/save"])
    s = mundo["d"] / "data" / "save"
    assert (s / "card1.mcd").read_text() == "tarjeta-1" and (s / "nueva.mcd").read_bytes() == b"nueva"   # lo que falta sí entra
    assert (mundo["d"] / "data" / "otro.txt").read_bytes() == b"nuevo" and (mundo["d"] / "Game").read_bytes().endswith(b"new")
    assert "data/save/card1.mcd" in r["skipped"]


def test_install_copia_antes_y_protege(mundo):
    z = mundo["tmp"] / "r.zip"
    _zip(z, {"Game": ELF + b"new", "data/save/card1.mcd": b"PISADA"})
    r = install.install({"id": "j", "name": "J", "folder": "j"}, z, "r.zip", "v2")
    assert (mundo["d"] / "data" / "save" / "card1.mcd").read_text() == "tarjeta-1"
    assert r["partidas"]["ok"] and partidas.list_snapshots("j")[0]["reason"] == "antes-de-actualizar"


def test_install_limpio_recupera_las_partidas(mundo):
    z = mundo["tmp"] / "r.zip"
    _zip(z, {"Game": ELF + b"v-vieja", "data/save/card1.mcd": b"DE FABRICA"})
    r = install.install({"id": "j", "name": "J", "folder": "j"}, z, "r.zip", "v1", clean=True)
    assert (mundo["d"] / "data" / "save" / "card1.mcd").read_text() == "tarjeta-1"          # no la de fábrica
    assert r["partidas"]["ok"]


def test_windows_copia_antes(mundo, monkeypatch):
    root = mundo["tmp"] / "Games" / "w"
    (root / "windows" / "saves").mkdir(parents=True)
    (root / "windows" / "game.exe").write_bytes(b"MZold")
    (root / "windows" / "saves" / "a.sav").write_text("ws")
    monkeypatch.setattr(juegos, "_known", lambda: {"w": {"paths": ["<dir>/saves"]}})
    monkeypatch.setattr(osver, "split", lambda lid: root)
    monkeypatch.setattr(osver, "find_exe", lambda d, hint="": "game.exe")
    monkeypatch.setattr(osver, "proton_path", lambda: "/x/proton")
    monkeypatch.setattr(osver, "set_active", lambda lid, which: {})
    z = mundo["tmp"] / "w.zip"
    _zip(z, {"game.exe": b"MZnew", "saves/a.sav": b"PISADA"})
    osver.install_windows("w", z)
    assert (root / "windows" / "saves" / "a.sav").read_text() == "ws"
    assert partidas.list_snapshots("w")[0]["reason"] == "antes-de-actualizar"
