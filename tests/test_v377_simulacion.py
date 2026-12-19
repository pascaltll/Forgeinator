"""v3.77 · Simulación del ciclo completo con las 21 entradas de la TABLA REAL: copiar, estropear, restaurar, actualizar por encima y
en limpio con un zip que trae partidas «de fábrica» encima. Árbol falso construido con las rutas exactas de cada juego."""
import json
import os
import zipfile
from pathlib import Path

import pytest

from hub import config, install, juegos, partidas

ELF = b"\x7fELF"
TABLE = json.loads(Path(juegos.__file__).with_name("partidas_conocidas.json").read_text(encoding="utf-8"))["games"]
IDS = sorted(TABLE)
FILE_EXT = (".json", ".ps2", ".mcd", ".sav", ".gci", ".dat", ".ini", ".cfg")


def _concrete(p: str) -> str:
    return p.replace("*", "USA").replace("?", "a")


def _make(gid, tmp, prefix_where):
    """Crea el árbol de un juego con sus rutas de partidas (+ ruido que NO debe copiarse). Devuelve (dest, home, {real: contenido})."""
    dest = tmp / "Games" / gid
    home = tmp / "home"
    (dest).mkdir(parents=True)
    home.mkdir(exist_ok=True)
    (dest / "Game").write_bytes(ELF + b"old")
    pfx = (dest / "proton-prefix") if prefix_where == "dentro" else (tmp / "Games" / "proton-prefix")
    made = {}
    for pat in TABLE[gid]["paths"]:
        pat = _concrete(pat)
        root = {"<dir>": dest, "<prefix>": pfx, "~": home}[pat.split("/")[0]]
        target = root / pat.split("/", 1)[1]
        if target.name.lower().endswith(FILE_EXT) and "." in target.name:
            files = [target]
        else:
            files = [target / "slot1.sav", target / "extra" / "slot2.sav"]
            noise = [target / "cache" / "x.bin", target / "ryunet_online.key"]
            for n in noise:
                n.parent.mkdir(parents=True, exist_ok=True)
                n.write_text("RUIDO")
        for f in files:
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text("ORIGINAL-" + f.name)
            made[f] = "ORIGINAL-" + f.name
    return dest, home, made


@pytest.fixture
def entorno(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "GAMES_DIR", tmp_path / "Games")
    monkeypatch.setattr(config, "LAUNCHER", tmp_path / "launcher")
    monkeypatch.setattr(config, "DATA", tmp_path / "datos")
    (tmp_path / "launcher" / "games").mkdir(parents=True)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path / "home"))
    install._LG_CACHE.clear()
    return tmp_path


def _zip(path, dest, gid, content):
    with zipfile.ZipFile(path, "w") as z:
        zi = zipfile.ZipInfo("Game")
        zi.external_attr = 0o755 << 16
        z.writestr(zi, ELF + b"new")
        for pat in TABLE[gid]["paths"]:
            pat = _concrete(pat)
            if not pat.startswith("<dir>/"):
                continue
            rel = pat.split("/", 1)[1]
            if rel.lower().endswith(FILE_EXT) and "." in rel.rsplit("/", 1)[-1]:
                z.writestr(rel, content)
            else:
                z.writestr(rel + "/slot1.sav", content)
                z.writestr(rel + "/extra/slot2.sav", content)
                z.writestr(rel + "/slot3-nueva.sav", "NUEVA")


@pytest.mark.parametrize("donde", ["dentro", "junto"])
@pytest.mark.parametrize("gid", IDS)
def test_copiar_estropear_restaurar(entorno, gid, donde):
    dest, home, made = _make(gid, entorno, donde)
    r = partidas.snapshot(gid, dest, "manual")
    assert r["ok"], (gid, r)
    assert r["files"] == len(made), (gid, r["files"], len(made))               # ni más (ruido) ni menos
    blob = b"".join(p.read_bytes() for p in (config.DATA / "partidas-previas" / gid).rglob("*") if p.is_file())
    assert b"RUIDO" not in blob
    for i, f in enumerate(made):
        f.write_text("ESTROPEADO") if i % 2 == 0 else f.unlink()
    out = partidas.restore(gid, dest, r["id"])
    assert out["ok"] and out["restored"] == len(made), (gid, out)
    assert {f: f.read_text() for f in made} == made
    for f in dest.rglob("ryunet_online.key"):
        assert f.read_text() == "RUIDO"


@pytest.mark.parametrize("modo", ["encima", "limpia"])
@pytest.mark.parametrize("gid", IDS)
def test_actualizar_no_pierde_partidas(entorno, gid, modo):
    dest, home, made = _make(gid, entorno, "dentro")
    z = entorno / "r.zip"
    _zip(z, dest, gid, "DE-FABRICA")
    r = install.install({"id": gid, "name": gid, "folder": gid}, z, "r.zip", "v2", clean=(modo == "limpia"), dest=dest)
    assert (dest / "Game").read_bytes().endswith(b"new"), (gid, "no actualizó")
    perdidas = {f: (f.read_text() if f.exists() else None) for f, v in made.items() if (not f.exists() or f.read_text() != v)}
    assert not perdidas, (gid, modo, perdidas)
    assert r["partidas"] is None or r["partidas"].get("ok") or r["partidas"].get("empty"), (gid, r["partidas"])
    if any(p.startswith("<dir>/") or p.startswith("~/") for p in TABLE[gid]["paths"]):
        assert partidas.list_snapshots(gid), (gid, "no hizo copia previa")


def test_las_dos_entradas_nuevas_de_la_tabla_funcionan(entorno):
    """Ghost of Sparta (README) y Poké Recompiled (script): se copian las partidas, no los cachés ni las copias propias del juego."""
    for gid in ("ad-arnaldolima1-gow-ghost-of-sparta-pc", "ad-sonsegajp-pokerecomp"):
        assert gid in TABLE
