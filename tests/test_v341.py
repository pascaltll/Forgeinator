"""v3.41 · El aviso tras comprobar dice cuántos juegos tienen versión nueva."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pytest  # noqa: E402

pytest.importorskip("pygame")


class _UI:
    def __init__(self, k, frozen=0):
        self.k, self.cfg = k, {"frozen": {str(i): 1 for i in range(frozen)}}

    def pendientes(self):
        return [None] * self.k


def test_resumen_de_la_comprobacion():
    import hub.ui as H
    assert H.UI._resumen_check(_UI(0), 26) == "Todo al día (26 comprobados)"
    assert H.UI._resumen_check(_UI(0, 3), 26).endswith("· 3 congelados sin tocar")
    assert H.UI._resumen_check(_UI(2), 26) == "2 con versión nueva: pulsa «Actualizar todo»"
