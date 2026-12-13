"""v3.57 · juegos que se compilan aquí."""
import subprocess

from hub import config, ready, srcbuild


def _git(d, *a):
    subprocess.run(["git", "-C", str(d), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True)


def test_compila_aparte_y_solo_cambia_si_sale_bien(tmp_path, monkeypatch):
    src, repo = tmp_path / "origen", tmp_path / "juego"
    src.mkdir()
    _git(src, "init", "-q", "-b", "main")
    (src / "v").write_text("uno")
    _git(src, "add", "v")
    _git(src, "commit", "-qm", "uno")
    subprocess.run(["git", "clone", "-q", str(src), str(repo)], check=True)
    old = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True).stdout
    (repo / "bin").write_text("viejo")
    (tmp_path / "marca").write_text(old)
    (src / "v").write_text("dos")
    _git(src, "commit", "-qam", "dos")
    monkeypatch.setattr(config, "LAUNCHER", tmp_path / "l")
    (tmp_path / "l/games").mkdir(parents=True)
    toml = (f'install_dir = "{repo}"\n[update]\ntype = "git-build"\nartifact = "bin"\nversion_file = "{tmp_path}/marca"\n'
            'build = "{CMD}"\n')
    t = tmp_path / "l/games/s.toml"
    srcbuild._toml.clear()
    t.write_text(toml.replace("{CMD}", "false"))
    job = srcbuild.Job({"id": "s", "name": "S"}, srcbuild.recipe("s"))
    job.run()
    assert job.state == "error" and (repo / "bin").read_text() == "viejo" and (tmp_path / "marca").read_text() == old
    srcbuild._toml.clear()
    t.write_text(toml.replace("{CMD}", "cp '$REPO'/v '$REPO'/bin && chmod +x '$REPO'/bin"))
    r = srcbuild.recipe("s")
    _git(repo, "fetch", "-q")
    assert srcbuild.read_state(r)["news"] == 1
    job = srcbuild.Job({"id": "s", "name": "S"}, r)
    job.run()
    assert job.state == "done", job.error
    assert (repo / "bin").read_text() == "dos" and (repo / "bin.prev").read_text() == "viejo" and srcbuild.read_state(r)["news"] == 0


def test_datos_de_psp(tmp_path):
    (tmp_path / "lcs/game").mkdir(parents=True)
    (tmp_path / "lcs/game/EBOOT.ELF").write_bytes(b"x")
    assert ready.scan(tmp_path) == str(tmp_path / "lcs/game")
