#!/usr/bin/env python3
"""Banco de fluidez de la interfaz (v3.34). Recorre Forgeinator solo, mide cada fotograma y dice dónde se pierde el tiempo.

Qué hace, en cada tema (y efectos normales o «modo ligero» con --ligero):
  · abre cada pestaña y mide el primer fotograma y los siguientes;
  · navega con la cruceta por toda la pantalla (abajo, derecha, arriba, izquierda);
  · desplaza listas largas con la rueda y manteniendo la cruceta pulsada (biblioteca de 150 juegos);
  · entra en cada categoría de Ajustes y en cada consola de Explorar, abre fichas, menús y ventanas;
  · cambia de tema y de paleta.
Por escenario: fotogramas, mediana, p95, peor, cuántos pasan de 22 ms (45 fps) y de 33 ms, y las funciones propias que más tardan.

Seguro en la consola: sin pantalla (SDL dummy), sin mando, con una casa y unos datos temporales, sin procesos externos, sin cambio de
sesión y sin sockets reales. Solo pulsa A donde abre una pantalla de la propia interfaz (categorías de Ajustes, consolas de Explorar);
nunca en botones de acción. Mide la CPU (lo que cuesta dibujar con pygame), no la GPU.

Uso:  python3 tools/bench_ui.py [--temas limpio,tinta] [--datos-reales] [--ligero] [--rapido] [--perfil] [--salida DIR]
      --datos-reales copia tu catálogo (no tus portadas) a la carpeta temporal: con los datos de prueba todo parece rápido.
Sale: DIR/bench.json, DIR/bench.md y una línea por escenario en la terminal."""
import argparse
import cProfile
import json
import os
import pstats
import statistics
import sys
import tempfile
import time
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FRAME_MS = 1000 / 45


def isolate():
    t = Path(tempfile.mkdtemp(prefix="bench-ui-"))
    home = t / "home"
    roms = home / "Nextcloud" / "Emulation" / "roms"
    for plat, ext, n in (("ps2", ".iso", 70), ("psx", ".chd", 50), ("snes", ".sfc", 30)):     # la misma biblioteca que las pruebas
        (roms / plat).mkdir(parents=True, exist_ok=True)
        for i in range(n):
            (roms / plat / f"Juego de prueba {plat} {i:03d} (USA){ext}").write_bytes(b"x")
    for d in ("Downloads", ".config", ".local/share", ".local/state", ".cache"):
        (home / d).mkdir(parents=True, exist_ok=True)
    os.environ.update(HUB_DATA=str(t / "data"), LAUNCHER_DIR=str(t / "l"), HUB_GAMES=str(t / "g"), HUB_CATALOG_DIR=str(t / "nosvc"),
                      HUB_CATALOG_URL="http://127.0.0.1:1/rpc", HUB_CATALOG_TOKEN_FILE=str(t / "tok"), HUB_CATALOG_LOG=str(t / "svc.log"),
                      SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", HUB_NO_PAD="1", HUB_NO_FONT_DL="1", HUB_NO_WATCH="1",
                      HUB_NOUPDATE="1", HUB_FOCUS_POLL="1", HUB_WINDOW=os.environ.get("BENCH_WINDOW", "1920x1080"), HUB_SYSFS=str(t / "sysfs"),
                      FORGEINATOR_SOCK=str(t / "f.sock"), QAM_RAIL_SOCK=str(t / "q.sock"), FORGEINATOR_NO_SYSTEMD="1",
                      HOME=str(home), XDG_CONFIG_HOME=str(home / ".config"), XDG_DATA_HOME=str(home / ".local/share"),
                      XDG_STATE_HOME=str(home / ".local/state"), XDG_CACHE_HOME=str(home / ".cache"))
    for k in ("SteamGameId", "SteamAppId", "GAMESCOPE_WAYLAND_DISPLAY"):
        os.environ.pop(k, None)
    return t


def fonts_from(real_home):
    """Las letras de los temas ya bajadas en el equipo (si las hay): sin ellas el dibujo no sería el real."""
    import shutil
    dst = Path(os.environ["HUB_DATA"]) / "fonts"
    dst.mkdir(parents=True, exist_ok=True)
    for src in (Path(real_home) / ".local/share/forgeinator/fonts",):
        if src.is_dir():
            for f in src.glob("*.ttf"):
                shutil.copy2(f, dst / f.name)


def real_lists(real_home):
    """--datos-reales: COPIA (nunca enlaza) tu catálogo y tus listas a la carpeta temporal; las portadas no (pesan y se descargarían)."""
    import shutil
    src, dst = Path(real_home) / ".local/share/forgeinator", Path(os.environ["HUB_DATA"])
    dst.mkdir(parents=True, exist_ok=True)
    n = 0
    for f in list(src.glob("*.json")) + list(src.glob("*.jsonl")):
        shutil.copy2(f, dst / f.name)
        n += 1
    if (src / "imports").is_dir():
        shutil.copytree(src / "imports", dst / "imports", dirs_exist_ok=True)
        n += len(list((dst / "imports").glob("*")))
    return n


def safe(H):
    """Nada sale fuera: ni procesos, ni navegador, ni cambio de sesión."""
    from hub import steamsetup
    fake = types.SimpleNamespace(Popen=lambda *a, **k: types.SimpleNamespace(poll=lambda: 1, pid=1, wait=lambda *a, **k: 1, stdout=iter(()), terminate=lambda: None, kill=lambda: None, returncode=1),
                                 run=lambda *a, **k: types.SimpleNamespace(returncode=1, stdout="", stderr=""), DEVNULL=-3, PIPE=-1, STDOUT=-2,
                                 CalledProcessError=Exception, TimeoutExpired=Exception, check_output=lambda *a, **k: b"", SubprocessError=Exception)
    H.subprocess = fake
    steamsetup.session_tool = lambda: None
    steamsetup.gamescope_running = lambda: False
    os.execv = os.execvp = lambda *a, **k: None
    import webbrowser
    webbrowser.open = lambda *a, **k: True
    H.UI.open_url = lambda self, *a, **k: None


class Bench:
    def __init__(self, ui, profile=True):
        self.u, self.profile, self.results = ui, profile, []

    def frames(self, n, before=None):
        out = []
        for i in range(n):
            if before:
                before(i)
            t0 = time.perf_counter()
            self.u.frame()
            out.append((time.perf_counter() - t0) * 1000)
        return out

    def press(self, act, frames_after=3):
        """Una pulsación como la del mando: entra por la cola de la interfaz y se dibujan los fotogramas que siguen."""
        self.u.press(act)
        return self.frames(frames_after)

    def scenario(self, theme, name, fn):
        prof = cProfile.Profile() if self.profile else None
        if prof:
            prof.enable()
        t0 = time.perf_counter()
        err = None
        try:
            times = fn()
        except Exception as ex:  # noqa: BLE001 — un escenario roto no tumba el banco; se anota
            times, err = [], f"{type(ex).__name__}: {ex}"
        wall = time.perf_counter() - t0
        if prof:
            prof.disable()
        r = summarize(times)
        r.update(theme=theme, name=name, wall_s=round(wall, 2), error=err, top=top_functions(prof) if prof else [])
        self.results.append(r)
        flag = "  ← ERROR " + err if err else ""
        print(f"{theme:8} {name:34} n={r['n']:4} med={r['p50']:6.1f} p95={r['p95']:6.1f} peor={r['max']:7.1f} >22ms={r['over22']:4} >33ms={r['over33']:4}{flag}", flush=True)
        return r


def summarize(times):
    if not times:
        return dict(n=0, p50=0.0, p95=0.0, max=0.0, first=0.0, over22=0, over33=0, mean=0.0)
    s = sorted(times)
    return dict(n=len(times), p50=round(statistics.median(s), 1), p95=round(s[min(len(s) - 1, int(len(s) * 0.95))], 1),
                max=round(s[-1], 1), first=round(times[0], 1), mean=round(statistics.fmean(s), 1),
                over22=sum(1 for t in times if t > FRAME_MS), over33=sum(1 for t in times if t > 33.3))


def top_functions(prof, n=8):
    st = pstats.Stats(prof)
    rows = []
    for (fn, line, name), (cc, nc, tt, ct, _) in st.stats.items():
        if "/hub/" in fn and name not in ("frame", "draw", "pump", "update", "<lambda>"):
            rows.append((ct, f"{Path(fn).name}:{line} {name}", nc))
    rows.sort(reverse=True)
    return [{"func": f, "cum_ms": round(ct * 1000, 1), "calls": c} for ct, f, c in rows[:n]]


def run_theme(b, theme, pal, quick):
    u = b.u
    reps = 1 if quick else 2
    u.set_look(theme=theme, pal=pal)
    u.modal = u.detail = None

    def tab(t, n=40):
        def f():
            u.modal = u.detail = None
            u.go_tab(t)
            return b.frames(n)
        return f

    def walk(t, moves):
        def f():
            u.modal = u.detail = None
            u.go_tab(t)
            out = b.frames(4)
            for _ in range(reps):
                for d, k in moves:
                    for _ in range(k):
                        out += b.press(d)
            return out
        return f

    def wheel(t, prep=None, steps=60):
        def f():
            import pygame
            u.modal = u.detail = None
            u.go_tab(t)
            if prep:
                prep()
            out = b.frames(4)
            for direction in (-3, 3):
                out += b.frames(steps, lambda i, d=direction: pygame.event.post(pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=d, flipped=False, precise_x=0.0, precise_y=float(d))))
            return out
        return f

    def hold(t, prep=None, secs=2.5):
        def f():
            u.modal = u.detail = None
            u.go_tab(t)
            if prep:
                prep()
            out = b.frames(4)
            for d in ("DOWN", "UP"):
                u.press(d, hold=True)
                out += b.frames(int(secs * 45))
                u.held.clear()
                out += b.frames(6)
            return out
        return f

    def library_ready():
        if not u.lib_loaded and not u.lib_busy:
            u.lib_load()
        end = time.time() + 20
        while (u.lib_busy or not u.lib_loaded) and time.time() < end:
            u.frame()
            time.sleep(0.01)
        u.lib_limit = 150

    def settings_tour():
        out = []
        u.modal = u.detail = None
        u.go_tab("settings")
        out += b.frames(4)
        for k, _, _ in u.SET_CATS:
            u.settings_open(k)
            out += b.frames(12)
            for _ in range(12 if not quick else 6):
                out += b.press("DOWN")
            for _ in range(12 if not quick else 6):
                out += b.press("UP")
            u.settings_back()
            out += b.frames(6)
        return out

    def explore_tour():
        out = []
        u.modal = u.detail = None
        u.go_tab("games")
        u.explore = "cats"
        out += b.frames(6)
        cats = [w.key for w in u.widgets if str(w.key).startswith(("cat:", "plat:", "exp:"))] or [None]
        for key in cats[: (3 if quick else 8)]:
            u.explore = "cats"
            out += b.frames(3)
            w = next((x for x in u.widgets if x.key == key), None)
            if w and w.cb:
                w.cb()                                   # abrir esa consola (pantalla propia, no lanza nada)
                out += b.frames(10)
                for _ in range(10):
                    out += b.press("DOWN")
        return out

    def detail_tour():
        out = []
        u.modal = None
        for e in u.entries[: (3 if quick else 6)]:
            u.go_tab("games")
            u.open_detail(e)
            out += b.frames(15)
            for _ in range(8):
                out += b.press("DOWN")
            u.detail = None
            out += b.frames(3)
        return out

    def menus():
        out = []
        u.go_tab("home")
        out += b.frames(3)
        for _ in range(reps):
            u.confirm("PRUEBA", "Ventana de confirmación del banco de fluidez, con un texto de varias líneas.", lambda: None)
            out += b.frames(20)
            u.modal = None
            out += b.frames(6)
            if u.entries:
                u.long_press_game(u.entries[0])
                out += b.frames(20)
                for d in ("DOWN", "DOWN", "UP"):
                    out += b.press(d)
                u.modal = None
                out += b.frames(6)
        return out

    def palettes():
        from hub import themes_fam
        out = []
        for p in themes_fam.FAMILIES[theme]["pals"]:
            u.set_look(theme=theme, pal=p[0])
            out += b.frames(8)
        u.set_look(theme=theme, pal=pal)
        return out

    cross = [("DOWN", 8), ("RIGHT", 6), ("UP", 8), ("LEFT", 6)]
    b.scenario(theme, "abrir Inicio", tab("home"))
    b.scenario(theme, "abrir Explorar", tab("games"))
    b.scenario(theme, "abrir Descargas", tab("downloads"))
    b.scenario(theme, "abrir Ajustes", tab("settings"))
    b.scenario(theme, "cruceta en Inicio", walk("home", cross))
    b.scenario(theme, "cruceta en Explorar", walk("games", cross))
    b.scenario(theme, "Explorar: cada consola", explore_tour)
    b.scenario(theme, "fichas de juego", detail_tour)
    b.scenario(theme, "Ajustes: cada categoría", settings_tour)
    b.scenario(theme, "biblioteca: rueda", wheel("library", library_ready))
    b.scenario(theme, "biblioteca: cruceta mantenida", hold("library", library_ready))
    b.scenario(theme, "Ajustes: rueda", wheel("settings"))
    b.scenario(theme, "menús y ventanas", menus)
    b.scenario(theme, "cambiar de paleta", palettes)


def report(results, meta, out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "bench.json").write_text(json.dumps({"meta": meta, "results": results}, ensure_ascii=False, indent=1), encoding="utf-8")
    lines = [f"# Banco de fluidez · {meta['fecha']} · v{meta['version']}", "",
             f"{meta['notas']}", "",
             "| Tema | Escenario | Fotogramas | Mediana ms | p95 ms | Peor ms | >22 ms | >33 ms |", "|---|---|---|---|---|---|---|---|"]
    for r in results:
        lines.append(f"| {r['theme']} | {r['name']} | {r['n']} | {r['p50']} | {r['p95']} | {r['max']} | {r['over22']} | {r['over33']} |")
    lines += ["", "## Dónde se va el tiempo (los 12 escenarios más lentos por p95)", ""]
    for r in sorted(results, key=lambda r: -r["p95"])[:12]:
        lines.append(f"### {r['theme']} · {r['name']} (p95 {r['p95']} ms)")
        lines += [f"- {t['func']}: {t['cum_ms']} ms en {t['calls']} llamadas" for t in r["top"][:6]]
        lines.append("")
    (out_dir / "bench.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--temas", default="", help="lista separada por comas (por defecto, los 5)")
    ap.add_argument("--ligero", action="store_true", help="con «modo ligero» (efectos al mínimo)")
    ap.add_argument("--rapido", action="store_true", help="menos repeticiones")
    ap.add_argument("--perfil", action="store_true", help="añade «dónde se va el tiempo» (cProfile); los tiempos salen 2-4× más altos")
    ap.add_argument("--datos-reales", action="store_true", help="copia tu catálogo y listas (no tus portadas) para medir con tu biblioteca")
    ap.add_argument("--salida", default=str(ROOT / "dist" / "bench"))
    a = ap.parse_args()
    real_home = os.path.expanduser("~")
    isolate()
    sys.path.insert(0, str(ROOT))
    fonts_from(real_home)
    copied = real_lists(real_home) if a.datos_reales else 0
    import hub.ui as H
    from hub import themes_fam
    safe(H)
    u = H.UI()
    u.cfg["fx"] = "perf" if a.ligero else "glass"
    real_inst = u.inst
    fake_ids = {e["id"] for e in u.entries[:6]}                                  # algunos juegos «instalados» para que Inicio tenga portadas
    u.inst = lambda e: (dict(real_inst(e), installed=True, version="1.0", launcher_id=e["id"], dir=str(Path(os.environ["HUB_GAMES"]) / e["id"]))
                        if e["id"] in fake_ids else real_inst(e))
    b = Bench(u, profile=a.perfil)
    themes = [t for t in (a.temas.split(",") if a.temas else themes_fam.ORDER) if t in themes_fam.FAMILIES]
    for t in themes:
        run_theme(b, t, themes_fam.FAMILIES[t]["pals"][0][0], a.rapido)
    u.running = False
    meta = {"fecha": time.strftime("%Y-%m-%d %H:%M"), "version": (ROOT / "VERSION").read_text().strip(), "ligero": a.ligero,
            "notas": f"Ventana {os.environ['HUB_WINDOW']}, SDL sin pantalla (mide CPU), {'modo ligero' if a.ligero else 'efectos normales'}, "
                     f"{'tu catálogo copiado (' + str(copied) + ' archivos, ' + str(len(u.entries)) + ' juegos)' if a.datos_reales else 'datos de prueba'}; "
                     "objetivo 45 fps = 22 ms por fotograma."}
    report(b.results, meta, Path(a.salida))
    bad = sorted(b.results, key=lambda r: -r["p95"])[:5]
    print("\nMás lentos (p95):", "; ".join(f"{r['theme']}/{r['name']} {r['p95']} ms" for r in bad))
    print("Informe:", Path(a.salida) / "bench.md")


if __name__ == "__main__":
    main()
