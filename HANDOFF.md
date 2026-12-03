# Estado y pendientes

## Dónde estamos (30-nov-2026)
- `main`: v3.26 (el mando responde al abrir desde el QAM). Última release publicada: v3.20.
- Probado en la Ally: controles y mando externo, y juegos lanzados desde QAM.

## Pendientes
0. Temas: Tinta (v3.29), Fósforo (v3.30), Bloque (v3.31) y Píxel (v3.32) hechos. Sigue Bloque, Píxel y Limpio, cada uno con composición y textura propias. Galería en `~/Games/QAM/_galeria` (servidor `systemctl --user start qam-galeria` no queda instalado).
1. Decidir si se publica la v3.26 (llevaría todo lo hecho desde la 3.20).
2. Limpieza de código: `ui.py` (clase de 380 métodos), `ui_detail.draw_detail`, `ui.pump`, `ui_modal.draw_modal`. Antes, pruebas que fijen el comportamiento.
3. `tests/test_v310.py::test_un_toque_normal_sigue_funcionando` falla en la Ally (en CI pasa). Sin diagnosticar.
4. `tests/run_tests.sh` apunta por defecto a la instalación antigua.
5. Tarjeta «Descargas» en QAM Rail.
