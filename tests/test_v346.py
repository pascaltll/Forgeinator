"""v3.46 · Reparaciones automáticas: script de Windows, carpeta anidada y contenedor."""
import types

from hub import autofix, config, despierta


def test_exe_sin_script_de_arranque(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "LAUNCHER", tmp_path / "l")
    d = tmp_path / "Juego"
    d.mkdir()
    (d / "Juego.exe").write_bytes(b"MZ")
    f = tmp_path / "l" / "games" / "j.toml"
    f.parent.mkdir(parents=True)
    f.write_text(f'id = "j"\ninstall_dir = "{d}"\n\n[run]\ntype = "binary"\nexe = "Juego.exe"\ncwd = "."\n')
    assert autofix.game("j")
    assert 'exe = "hub-run.sh"' in f.read_text()
    sh = (d / "hub-run.sh").read_text()
    assert '"$HERE/Juego.exe"' in sh and "$HERE/../" not in sh
    assert 'exe = "Juego.exe"' in (f.parent / "j.toml.antes-de-reparar").read_text()
    assert autofix.game("j") == []                                   # ya arreglado: no toca nada


def test_encuentra_contenedores():
    assert despierta.find(["distrobox", "enter", "fedora", "--", "bash"]) == {"fedora": True}
    assert despierta.find(["sh", "-c", "podman start wine-build"]) == {"wine-build": False}
    assert despierta.find(["/juego/run"]) == {}


def test_arranca_solo_si_esta_parado(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    calls, seen = [], []

    def fake(running):
        def run(argv, **k):
            seen.append(argv)
            calls.append(argv[0])
            return types.SimpleNamespace(returncode=0, stdout=f"{running} {'a' * 64}\n")
        return run

    assert despierta.wake("x", run=fake("true")) == "" and calls == ["podman"]
    calls.clear()
    assert "arrancado" in despierta.wake("x", run=fake("false")) and calls == ["podman", "systemd-run"]
    assert "KillMode=process" in seen[-1]
    assert (tmp_path / "containers" / "overlay-containers" / ("a" * 64) / "userdata").is_dir()
