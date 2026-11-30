"""Salvaguarda: durante las pruebas no hay herramienta real para cambiar de sesión."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from hub import steamsetup  # noqa: E402


def test_no_hay_herramienta_real(monkeypatch):
    monkeypatch.setattr(steamsetup.shutil, "which", lambda name: "/usr/bin/" + name)
    assert steamsetup.session_tool() is None
    monkeypatch.setattr(steamsetup.shutil, "which", lambda name: "/tmp/falsa/" + name)
    assert steamsetup.session_tool() == "/tmp/falsa/steamos-session-select"
