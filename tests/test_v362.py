"""v3.62 · Instalar una versión: fija lo que hace la interfaz (escrito y pasado ANTES de sacar la lógica a hub/instalar.py).
Los dobles se ponen sobre los módulos, así valen igual si el código cambia de sitio."""
import types
from pathlib import Path

import pytest

from hub import config, history, install, library, osver, srcbuild
from hub import ui as H

E = {"id": "j", "name": "Juego", "repo": "u/j"}
LINUX = {"name": "j-linux.zip", "url": "https://x/l.zip", "sha256": "abc", "class": {"os": "linux"}}
LINUX2 = {"name": "j-linux-b.zip", "url": "https://x/b.zip", "class": {"os": "linux"}}


class Mgr:
    def __init__(self, items=()):
        self.items, self.added = list(items), []

    def list(self):
        return self.items

    def add(self, url, dest, name="", sha256=None, meta=None):
        self.added.append({"url": url, "dest": str(dest), "name": name, "sha256": sha256, "meta": meta})


@pytest.fixture
def game(monkeypatch):
    st = {"inf": {"installed": True, "version": "v1", "launcher_id": "lj", "dir": "/nada"}, "os": {}, "recipe": None, "calls": []}
    monkeypatch.setattr(srcbuild, "recipe", lambda lid: st["recipe"])
    monkeypatch.setattr(osver, "set_active", lambda lid, which: st["calls"].append(("activar", lid, which)))
    monkeypatch.setattr(config, "path", lambda k: Path("/descargas"))
    f = types.SimpleNamespace(modal=None, focus="f", mgr=Mgr(), sel_asset={}, sel_win={}, _osv={}, toasts=[], cfg={"link_in_project": True},
                              rel={"tag": "v2", "assets": [LINUX, LINUX2], "win_assets": []}, view="linux", _inst_c=1)
    f.inst = lambda e: st["inf"]
    f.rel_for = lambda e: f.rel
    f.asset_view = lambda *a: f.view
    f.os_state = lambda lid: st["os"]
    f.toast = f.toasts.append
    f.src_update = lambda e: st["calls"].append(("compilar",))
    f.install_windows_dl = lambda e, fresh=False: st["calls"].append(("windows", fresh))
    f._own_upd_note = lambda inf: ""
    f._auto_libcwd = lambda e: st["calls"].append(("libcwd",))
    f.do_install = lambda e, clean=None: H.UI.do_install(f, e, clean)
    return f, st


def test_compilado_no_se_pisa_con_una_release(game):
    f, st = game
    st["recipe"] = {"x": 1}
    f.do_install(E)
    assert st["calls"] == [("compilar",)] and not f.mgr.added


def test_solo_windows_va_por_windows(game):
    f, st = game
    f.rel, f.view = {"tag": "v2", "assets": [], "win_assets": [{"name": "w"}]}, "windows"
    f.do_install(E)
    assert st["calls"] == [("windows", False)] and not f.mgr.added


def test_sin_build_avisa(game):
    f, st = game
    f.rel = {"tag": "v2", "assets": [], "win_assets": []}
    f.do_install(E)
    assert f.toasts == ["No hay un build compatible para descargar (ni para Linux ni para Windows)"] and not f.mgr.added


def test_cambiar_de_version_pregunta_limpia_o_encima(game):
    f, st = game
    f.do_install(E)
    assert not f.mgr.added and f.focus is None
    assert f.modal["title"] == "Instalar v2 (ahora tienes v1)" and f.modal["prev"] == "f"
    assert [o[0] for o in f.modal["options"]] == ["INSTALAR LIMPIA (guarda la actual en .prev)", "INSTALAR POR ENCIMA"]
    f.modal["options"][0][1]()
    assert f.mgr.added[0]["meta"]["clean"] is True


def test_descarga_con_sus_datos(game):
    f, st = game
    f.sel_asset["j"] = 9                              # fuera de rango: el último
    f.do_install(E, clean=False)
    assert f.mgr.added == [{"url": "https://x/b.zip", "dest": "/descargas", "name": "j-linux-b.zip", "sha256": None,
                            "meta": {"install": "j", "version": "v2", "asset": "j-linux-b.zip", "title": "Juego", "clean": False}}]
    assert f.toasts == ["Añadida a DESCARGAS; se instalará sola al terminar"] and f.dl_pulse > 0


def test_no_se_descarga_dos_veces(game):
    f, st = game
    f.mgr = Mgr([types.SimpleNamespace(meta={"install": "j"}, state="paused")])
    f.do_install(E, clean=False)
    assert f.toasts == ["Ya se está descargando"] and not f.mgr.added


def test_no_instala_linux_dentro_de_la_carpeta_de_windows(game):
    f, st = game
    st["os"] = {"split": True, "active": "windows", "linux": False}
    f.do_install(E, clean=False)
    assert "solo tiene la versión de Windows" in f.toasts[0] and not f.mgr.added
    st["os"] = {"split": True, "active": "windows", "linux": True}
    f._osv["lj"] = 1
    f.do_install(E, clean=False)
    assert ("activar", "lj", "linux") in st["calls"] and "lj" not in f._osv and f.mgr.added


# ── al terminar la descarga ──
def done(game, monkeypatch, res=None, error=None, link=None):
    f, st = game
    rec = st["calls"]

    def fake_install(e, path, asset, version, clean=False):
        rec.append(("instalar", str(path), asset, version, clean))
        if error:
            raise error
        return dict({"exe": "j", "dir": "/juego", "launcher_id": "lj", "update": None, "backup": None}, **(res or {}))
    monkeypatch.setattr(install, "install", fake_install)
    monkeypatch.setattr(library, "link_get", lambda i: link)
    for n in ("place", "place_rom", "place_default"):
        monkeypatch.setattr(library, n, lambda *a, n=n: rec.append((n,)))
    monkeypatch.setattr(history, "record", lambda *a, **k: rec.append(("historia",) + a[:3]))
    f.entry = lambda i: E if i == "j" else None
    d = types.SimpleNamespace(meta={"install": "j", "version": "v2", "asset": "a.zip", "clean": True}, path="/d/a.zip")
    H.UI._on_done(f, d)
    return f, st, d


def test_instalado_sin_copia(game, monkeypatch):
    f, st, d = done(game, monkeypatch)
    assert st["calls"] == [("instalar", "/d/a.zip", "a.zip", "v2", True), ("historia", "lj", "instalar", True)]
    assert d.meta["phase"] == "Instalado" and d.meta["result"]["dir"] == "/juego" and f._inst_c is None
    assert f.toasts == ["Juego: instalado"]


def test_actualizacion_coloca_tu_copia_y_lo_cuenta(game, monkeypatch):
    f, st, d = done(game, monkeypatch, {"update": {"replaced": 3, "skipped": [1, 2]}, "backup": "/j.prev", "restored": 4, "exe": ""}, link="/iso")
    assert [c[0] for c in st["calls"]] == ["instalar", "place", "place_rom", "place_default", "libcwd", "historia"]
    assert st["calls"][-1] == ("historia", "lj", "actualizar", True)
    assert d.meta["phase"] == "Instalado (sin ejecutable detectado: revisa el .toml)"
    assert f.toasts == ["Juego: instalado · 3 archivos reemplazados (copia en .hub-replaced) · 2 respetados · tu copia anterior está en j.prev (4 archivos recuperados)"]


def test_fallo_al_instalar(game, monkeypatch):
    f, st, d = done(game, monkeypatch, error=ValueError("zip roto"))
    assert d.meta["phase"] == "Error al instalar: ValueError: zip roto" and f.toasts == ["Falló la instalación (ValueError): zip roto"]
    assert st["calls"][-1] == ("historia", "j", "instalar", False)
