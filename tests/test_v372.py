"""v3.72 · Enlazar tu copia en un juego ya instalado desde Forge: se enlaza y además se coloca en su carpeta."""
from hub import nuevo
from test_v366 import sandbox  # noqa: F401

GAME = {"id": "cat-z", "name": "Zelda", "repo": "u/z", "platform": "Nintendo 3DS", "requires": {"place": "game.3ds"}}


def mundo(monkeypatch, folder):
    monkeypatch.setattr(nuevo.catalog, "load", lambda: [GAME])
    monkeypatch.setattr(nuevo.install, "launcher_games", lambda: [{"id": "zz", "dir": folder}])
    monkeypatch.setattr(nuevo.install, "installed_info", lambda e, *a: {"installed": True, "launcher_id": "zz", "dir": folder, "version": "1"})


def test_de_un_instalado_se_sabe_si_pide_copia(sandbox, monkeypatch):
    mundo(monkeypatch, sandbox / "juego")
    r = nuevo.mine("zz")
    assert r == {"ok": True, "id": "cat-z", "need": True, "need_line": r["need_line"], "copy_name": ""}
    assert nuevo.mine("otro")["ok"] is False


def test_enlazar_la_coloca_en_la_carpeta_del_juego(sandbox, monkeypatch):
    folder = sandbox / "juego"
    folder.mkdir()
    rom = sandbox / "mio.3ds"
    rom.write_bytes(b"X" * 64)
    mundo(monkeypatch, folder)
    r = nuevo.use("cat-z", str(rom), True)
    assert r["ok"] and r["placed"] and (folder / "game.3ds").samefile(rom)
    assert rom.read_bytes() == b"X" * 64 and nuevo.mine("zz")["copy_name"] == "mio.3ds"
