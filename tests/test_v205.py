"""v2.05: tema Cristal (paneles translúcidos), Explorar con buscador y filtros, anillos y bordes de Descargas sin escalones."""
import pytest

pygame = pytest.importorskip("pygame")
pytestmark = pytest.mark.ui

from conftest import shot
from test_descargas_v165 import _D


@pytest.fixture()
def ui():
    import hub.ui as H
    u = H.UI()
    yield u
    u.running = False


def _escalones(sf, caja):
    """Cuántos píxeles de la caja tienen un valor intermedio entre el fondo y el borde del anillo: si es 0, el borde está sin suavizar."""
    return len({tuple(sf.get_at((x, y)))[:3] for x in range(caja[0], caja[0] + caja[2]) for y in range(caja[1], caja[1] + caja[3])})












def test_explorar_tiene_buscador_y_filtros(ui):
    ui.go_tab("games")
    for _ in range(4):
        ui.frame()
    keys = {w.key for w in ui.widgets}
    assert "search_all" in keys
    assert "chip:Instalados" not in keys, "v2.26: un filtro vacío (aquí no hay nada instalado) no se dibuja"
    shot(ui, "76_explorar_v205.png")


def test_el_buscador_de_explorar_lleva_a_la_lista_filtrada(ui):
    ui.go_tab("games")
    ui.frame()
    next(w for w in ui.widgets if w.key == "search_all").cb()
    assert ui.pending_osk is not None or ui.modal, "abre el teclado"
    cb = ui.pending_osk[1] if ui.pending_osk else None
    if cb:
        cb("silent")
        assert ui.explore == "list" and ui.query == "silent" and ui.filter == "Todos"


def test_anillo_de_descarga_con_bordes_suaves(ui):
    ui.set_look(theme="prototipo")
    ui.screen.fill((0, 0, 0))
    ui.ring_progress(200, 200, 46, 0.4, (255, 138, 61), track=(40, 40, 40), th=7)
    assert _escalones(ui.screen, (150, 150, 100, 100)) > 12, "tiene tonos intermedios (suavizado)"
    n = len(ui._ring_c)
    ui.ring_progress(200, 200, 46, 0.4, (255, 138, 61), track=(40, 40, 40), th=7)
    assert len(ui._ring_c) == n, "se reutiliza, no se vuelve a dibujar"
    for f in (0, 0.01, 1.0, 1.5, -1):
        ui.ring_progress(200, 200, 46, f, (255, 138, 61))      # extremos sin fallar




def test_descargas_en_todos_los_temas_dibuja_y_captura(ui):
    ds = [_D(1, "done", 1, "A"), _D(2, "active", .4, "B"), _D(3, "error", 0, "C"), _D(4, "queued", 0, "D")]
    ui.mgr.list = lambda: ds
    for th in ("dark", "light", "quiver", "prototipo", "cristal"):
        ui.set_look(theme=th, fx="glass")
        ui.go_tab("downloads")
        for _ in range(4):
            ui.frame()
        shot(ui, f"77_descargas_{th}.png")
    ui.set_look(theme="dark")


