"""v3.34 · Fluidez: JUGAR no congela la interfaz, Explorar e Inicio no recorren todo el catálogo en cada fotograma,
y el banco de fluidez resume bien sus medidas."""
import importlib.util
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import pytest  # noqa: E402

from hub import esde, history, platformart  # noqa: E402


def test_historial_no_espera_a_distrobox(monkeypatch):
    slow = []

    def refresh():
        slow.append(1)
        time.sleep(0.5)
        history._CONT.update(t=time.time(), v=["caja (fedora)"])
        return history._CONT["v"]

    monkeypatch.setattr(history, "_refresh_containers", refresh)
    monkeypatch.setitem(history._CONT, "t", 0.0)
    monkeypatch.setitem(history._CONT, "v", ["vieja (arch)"])
    monkeypatch.setitem(history._CONT, "busy", False)
    t0 = time.perf_counter()
    assert history.containers() == ["vieja (arch)"]                  # lo anterior, al momento
    assert time.perf_counter() - t0 < 0.1
    history.containers()                                            # una sola renovación a la vez
    end = time.time() + 3
    while history._CONT.get("busy") and time.time() < end:
        time.sleep(0.02)
    assert slow == [1] and history.containers() == ["caja (fedora)"]


def test_logo_y_sistema_se_recuerdan():
    platformart.path_for.cache_clear()
    platformart.path_for("PlayStation 2")
    platformart.path_for("PlayStation 2")
    assert platformart.path_for.cache_info().hits >= 1
    assert esde.system_for("Sony PlayStation 2") == esde.system_for("Sony PlayStation 2")
    assert esde.system_for.cache_info().hits >= 1


class _Fake:
    def __init__(self, n):
        self.entries = [{"id": f"j{i}", "platform": "PS2" if i % 2 else "PSP", "tags": [], "repo": "a/b"} for i in range(n)]
        self.rel, self.cfg, self.calls = {}, {}, 0
        self._inst_c = (0, {})

    def inst(self, e):
        self.calls += 1
        return {"installed": e["id"] in ("j1", "j2"), "version": "1"}

    def _juegos(self):                                      # v3.68: los recuentos son por juego
        from hub import ui_explore
        return ui_explore.ExploreMixin._juegos(self)

    def rk(self, e):
        return e["id"]

    def build_kind(self, e):
        return ("linux",)

    def frozen(self, e):
        return False


def test_explorar_cuenta_una_vez(monkeypatch):
    pytest.importorskip("pygame")
    from hub import ui_explore, ui_home
    f = _Fake(3000)
    cls = next(v for v in vars(ui_explore).values() if isinstance(v, type) and hasattr(v, "_explore_counts"))
    first = cls._explore_counts(f)
    n = f.calls
    assert cls._explore_counts(f) is first and f.calls == n             # segundo fotograma: nada que recorrer
    assert first[0] == {"PS2": 1500, "PSP": 1500} and first[1]["PS2"] == 1 and first[4] == 3000
    f.rel["j1"] = {"tag": "2"}                                          # llegó una release: se recalcula
    assert cls._explore_counts(f)[3] == 1
    hcls = next(v for v in vars(ui_home).values() if isinstance(v, type) and hasattr(v, "_home_installed"))
    h = hcls._home_installed(f)
    n = f.calls
    assert hcls._home_installed(f) is h and f.calls == n and [e["id"] for e, *_ in h] == ["j1", "j2"]


def test_resumen_del_banco():
    spec = importlib.util.spec_from_file_location("bench_ui", ROOT / "tools" / "bench_ui.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    r = m.summarize([5, 10, 30, 40, 8])
    assert r["n"] == 5 and r["over22"] == 2 and r["over33"] == 1 and r["max"] == 40 and r["first"] == 5
    assert m.summarize([])["n"] == 0
