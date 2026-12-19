"""v3.35 · Primer fotograma: lo de otras pestañas se prepara con la interfaz quieta, en trozos, y el archivo de enlaces
no se comprueba miles de veces por fotograma."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pytest  # noqa: E402

pygame = pytest.importorskip("pygame")
from hub import library  # noqa: E402


def test_enlaces_se_comprueban_una_vez_por_fotograma(monkeypatch, tmp_path):
    f = tmp_path / "links.json"
    f.write_text('{"a": "/x"}')
    monkeypatch.setattr(library, "LINKS", f)
    monkeypatch.setattr(library, "_LINKS_C", [None, None, -1])
    monkeypatch.setattr(library, "_FRAME", [0])
    library.frame_tick()
    calls = []
    real = type(f).stat
    monkeypatch.setattr(type(f), "stat", lambda self, *a, **k: (calls.append(1), real(self, *a, **k))[1])
    for _ in range(500):
        assert library.link_get("a") == "/x"
    assert len(calls) == 1
    f.write_text('{"a": "/y"}')
    library.frame_tick()                                 # fotograma siguiente: ve el cambio de otro programa
    assert library.link_get("a") == "/y"


class _UI:
    PREWARM_IDLE, PREWARM_BUDGET = 1.0, 0.006
    t_user, rel, entries, modal, W, H = 0.0, {}, [], None, 10, 10

    def __init__(self, n):
        self.cfg, self.done, self.n_tasks = {"theme": "limpio"}, [], n

    def _prewarm_tasks(self):
        for i in range(self.n_tasks):
            yield lambda i=i: (time.sleep(0.001), self.done.append(i))


def test_prepara_solo_quieta_y_por_trozos():
    import hub.ui as H
    u = _UI(60)
    u.t_user = time.time()                          # acaba de pulsar algo
    H.UI._prewarm(u)
    assert u.done == []
    u.t_user = time.time() - 5
    t = time.perf_counter()
    H.UI._prewarm(u)
    assert 0 < len(u.done) < 60 and time.perf_counter() - t < 0.05      # un trozo, no todo de golpe
    for _ in range(100):
        H.UI._prewarm(u)
    assert u.done == list(range(60)) and u._prewarm_st[2]


def test_eventos_de_ventana_no_cuentan_como_actividad():
    import hub.ui as H
    assert pygame.KEYDOWN in H._USER_EV and pygame.FINGERDOWN in H._USER_EV
    assert pygame.WINDOWEXPOSED not in H._USER_EV and pygame.VIDEOEXPOSE not in H._USER_EV
