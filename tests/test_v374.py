"""v3.74 · Tabla de partidas conocidas: dónde guarda cada juego (carpeta, ~ o prefijo de Proton) y qué nunca se copia."""
import fnmatch
import json
import re
from pathlib import Path

from hub import juegos

TABLE = Path(juegos.__file__).with_name("partidas_conocidas.json")
SECRET = ["ryunet_online.key", "ryunet_online_keys.txt", "player-key.json", "algo.pem", "mi-token.txt"]


def test_la_tabla_es_valida():
    t = json.loads(TABLE.read_text(encoding="utf-8"))
    assert t["v"] == 1 and len(t["games"]) >= 18
    for gid, e in t["games"].items():
        assert e["paths"], gid
        for p in e["paths"]:
            assert re.match(r"^(<dir>|<prefix>|~)/", p), (gid, p)
            assert ".." not in p.split("/") and "/home/" not in p and "bazzite" not in p, (gid, p)
            assert not any(fnmatch.fnmatch(p.rsplit("/", 1)[-1], x) for x in juegos.ALWAYS_EXCLUDE), (gid, p)  # nunca una ruta ya excluida


def test_nada_secreto_pasa_el_filtro():
    for name in SECRET:
        assert juegos.is_excluded(name), name
    assert juegos.is_excluded("logs/x.txt") and juegos.is_excluded("cache/shaders/a.bin") and juegos.is_excluded("Partition5.img")
    assert not juegos.is_excluded("card1.mcd") and not juegos.is_excluded("saves/slot1.sav")


def test_juntar_tabla_y_preserve_sin_repetir():
    s = juegos.saves_of(["saves/"], False, known=["<dir>/saves", "<dir>/data/save"])
    assert s["paths"] == ["<dir>/saves", "<dir>/data/save"]
    assert juegos.saves_of([], False, known=["~/.config/X/saves"])["paths"] == ["~/.config/X/saves"]


def test_prefijo_de_proton_dentro_o_junto_a_la_carpeta(tmp_path):
    a = tmp_path / "a" / "windows"
    a.mkdir(parents=True)
    (tmp_path / "a" / "proton-prefix").mkdir()          # junto a la carpeta (como GoW 2 HD)
    assert juegos.prefix_marker(a) == "<dir>/../proton-prefix"
    b = tmp_path / "b"
    (b / "proton-prefix").mkdir(parents=True)           # dentro (como Quest 64)
    assert juegos.prefix_marker(b) == "<dir>/proton-prefix"
    assert juegos.prefix_marker(tmp_path / "nada") is None


def test_la_ficha_lleva_prefijo_solo_si_alguna_ruta_lo_usa():
    s = juegos.saves_of([], False, known=["<prefix>/drive_c/users/steamuser/AppData/Local/Q/saves"], prefix="<dir>/proton-prefix")
    assert s["prefix"] == "<dir>/proton-prefix"
    assert "prefix" not in juegos.saves_of([], False, known=["<dir>/saves"], prefix="<dir>/proton-prefix")


def test_reglas_de_un_juego_por_su_id():
    assert "<dir>/saves" in juegos.known_paths("ad-novapowers0-db-final-bout-recomp")
    assert juegos.known_paths("juego-que-no-existe") == []


def test_exclusion_propia_de_un_juego():
    s = juegos.saves_of([], False, known=["<dir>/user"], extra_exclude=["mods"])
    assert "mods" in s["exclude"] and "cache" in s["exclude"]
    assert "mods" in juegos.known_exclude("albs")
