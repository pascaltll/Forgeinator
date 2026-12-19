"""v3.77 · Forgeinator y GameFix deben ver EXACTAMENTE las mismas partidas en cada juego de la tabla (contrato). Se salta si no hay GameFix."""
import importlib.util
import json
import os
import sys
from pathlib import Path

import pytest

from hub import juegos, partidas
from test_v377_simulacion import IDS, TABLE, _make, entorno  # noqa: F401

GF = Path(__file__).resolve().parents[2] / "gamefix"
pytestmark = pytest.mark.skipif(not (GF / "gamefix" / "saves.py").is_file(), reason="sin GameFix al lado")


def _gamefix():
    sys.path.insert(0, str(GF))
    for k in [k for k in sys.modules if k == "gamefix" or k.startswith("gamefix.")]:
        del sys.modules[k]
    import gamefix.saves as s
    return s


@pytest.mark.parametrize("donde", ["dentro", "junto"])
@pytest.mark.parametrize("gid", IDS)
def test_mismas_partidas(entorno, gid, donde):
    dest, home, made = _make(gid, entorno, donde)
    card = partidas.card(gid, dest)
    mias = {str(p) for p, _m in partidas.expand(card, dest)}
    s = _gamefix()
    pats, pfx = s.ficha_rules(card, str(dest))
    # GameFix busca con las mismas reglas: comparar patrones expandidos con glob
    import glob
    suyas = set()
    for pat in pats:
        real = pat.replace("<base>", glob.escape(str(dest)))
        real = (glob.escape(str(home)) + real[1:]) if real.startswith("~/") else real
        for h in glob.glob(real, recursive=True):
            for dp, _d, fs in (os.walk(h) if os.path.isdir(h) else [(os.path.dirname(h), [], [os.path.basename(h)])]):
                for n in fs:
                    p = os.path.join(dp, n)
                    rel = (os.path.basename(h) + "/" + os.path.relpath(p, h)) if os.path.isdir(h) else n
                    if not s.is_excluded(rel, card.get("exclude") or []):
                        suyas.add(p)
    assert mias == suyas, (gid, sorted(mias ^ suyas)[:6])
