"""v3.38 · ACTUALIZAR TODO: instala de una vez lo que tiene versión nueva, sin lo congelado."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pytest  # noqa: E402

pytest.importorskip("pygame")


class _Mgr:
    def list(self):
        return []


class _UI:
    def __init__(self, filas, congelados=()):
        self.filas, self.cfg, self.mgr = filas, {"frozen": {k: 1 for k in congelados}}, _Mgr()
        self.instalados, self.avisos, self.modal, self.focus, self.checked = [], [], None, None, 0

    def _home_installed(self):
        return self.filas

    def frozen(self, e):
        return e["id"] in self.cfg["frozen"]

    def do_install(self, e, clean=None):
        self.instalados.append((e["id"], clean))

    def toast(self, m):
        self.avisos.append(m)

    def confirm(self, title, msg, cb):
        self.modal = (title, msg, cb)

    def check_all(self):
        self.checked += 1


def _fila(i, upd=True, assets=True):
    return ({"id": i, "name": i.upper()}, {"version": "v1"}, upd, {"tag": "v2", "assets": [{"name": "a"}] if assets else []})


def test_actualiza_lo_pendiente_y_salta_lo_congelado():
    import hub.ui as H
    u = _UI([_fila("a"), _fila("b"), _fila("c", upd=False), _fila("d", assets=False), _fila("e")], congelados=["b"])
    u.pendientes = lambda: H.UI.pendientes(u)
    H.UI.update_all(u)
    assert u.modal and u.modal[0].startswith("Actualizar 2 juego")
    assert "A:" in u.modal[1] and "B:" not in u.modal[1]
    u.modal[2]()
    assert u.instalados == [("a", False), ("e", False)]       # por encima, sin preguntar uno a uno


def test_sin_pendientes_busca_versiones():
    import hub.ui as H
    u = _UI([_fila("a", upd=False)])
    u.pendientes = lambda: H.UI.pendientes(u)
    H.UI.update_all(u)
    assert u.modal is None and u.checked == 1
