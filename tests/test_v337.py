"""v3.37 · Juegos que se actualizan solos (hub/selfupd.py)."""
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from hub import selfupd  # noqa: E402


def _juego(d: Path):
    d.mkdir(parents=True, exist_ok=True)
    (d / "BT4decomp").write_bytes(b"x" * 1_200_000)
    os.chmod(d / "BT4decomp", 0o755)
    (d / "BT4_VERSION.txt").write_text("BT4 B14 Rev2 | 0.1.39.6 R1 1.16\n")
    (d / ".release_version").write_text("v0.1.39.6-R1.17")
    (d / "update").mkdir(exist_ok=True)
    (d / "update" / "result_seen.txt").write_text("ok")


def test_mas_nueva_no_ofrece_volver_atras():
    assert selfupd.mas_nueva("v0.1.40.0-R4.6", "v0.1.39.6-R1.17")
    assert not selfupd.mas_nueva("v0.1.40.0-R4.4", "v0.1.40.0-R4.6")
    assert not selfupd.mas_nueva("v1.2", "v1.2")
    assert selfupd.mas_nueva("nightly-b", "nightly-a")        # sin números: distinta = hay algo


def test_sin_cambios_no_hay_aviso(tmp_path):
    _juego(tmp_path)
    e = selfupd.estado(tmp_path)
    assert e["own"] and not e["changed"] and not e["staged"]
    assert "R1 1.16" in e["game_version"]


def test_el_juego_se_actualiza_solo(tmp_path):
    _juego(tmp_path)
    selfupd.marcar(tmp_path, "v0.1.39.6-R1.17")
    time.sleep(0.01)
    (tmp_path / "BT4decomp").write_bytes(b"y" * 1_300_000)      # lo cambió el propio juego
    e = selfupd.estado(tmp_path)
    assert e["changed"]
    inf = {"version": "v0.1.39.6-R1.17", "selfupd": e}
    assert not selfupd.hay_actualizacion(inf, "v0.1.40.0-R4.6")   # no se sabe en qué versión está: no se ofrece a ciegas


def test_release_descargada_y_sin_aplicar(tmp_path):
    _juego(tmp_path)
    selfupd.marcar(tmp_path, "v1")
    z = tmp_path / "update" / "juego-linux-x64.zip"
    z.write_bytes(b"zip")
    os.utime(z, (time.time() + 5, time.time() + 5))
    assert selfupd.estado(tmp_path)["staged"][0] == "juego-linux-x64.zip"


def test_instalacion_antigua_se_adopta_si_nada_es_posterior_al_sello(tmp_path):
    _juego(tmp_path)
    t = time.time()
    for n in ("BT4decomp", "BT4_VERSION.txt"):
        os.utime(tmp_path / n, (t - 100, t - 100))
    assert not selfupd.estado(tmp_path)["changed"]
    assert (tmp_path / selfupd.REGISTRO).is_file()


def test_sin_actualizador_propio_no_se_vigila(tmp_path):
    (tmp_path / "juego").write_bytes(b"x" * 1_200_000)
    os.chmod(tmp_path / "juego", 0o755)
    assert selfupd.estado(tmp_path) == {"own": False, "changed": False, "staged": None, "game_version": ""}
