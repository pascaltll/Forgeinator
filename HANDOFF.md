# Estado y pendientes

## 20-12-2026 · 3.76–3.78 · caza de errores y revisión de juegos
- 3.76: copia de partidas con carpetas con corchetes (antes no copiaba nada), rutas demasiado amplias rechazadas, más secretos excluidos. 3.77: simulación con la tabla real (`tests/test_v377_simulacion.py`, `_cruce.py` contra GameFix, `_basura.py` fuzz de lectores). 3.78: `_template.toml` ya no cuenta como juego.
- Revisión juego por juego en `docs/revision-juegos-2026-12-20.md`. **Pendiente de decidir con el usuario:** `ctr-nitrofueled` (datos y partidas, sin Steam) frente a `octr-nitrofueled-pc` (nueva, vacía, con Steam).
- Dev 3.78 instalada en la Ally (a mano, respaldo en `~/Games/QAM/backups/forgeinator-dev-antes-3.77`). Sin subir. Falta: probar una actualización real y la pantalla para restaurar copias.

## 19-12-2026 · 3.75 · copia de partidas antes de actualizar (paso 4 del contrato)
- `hub/partidas.py`: `snapshot`, `restore`, `protect`, `put_back`, `list_snapshots`; enganchado en `install.install` (por encima y limpia) y `osver.install_windows`; `apply_update(protect=…)`. Copias en `<datos>/partidas-previas/<juego>/` (5 últimas). Pruebas: `tests/test_v375.py`.
- Falta: una pantalla para ver/restaurar esas copias (hoy solo `python3 -m hub.partidas …`), y probarlo con una actualización real.


## 19-12-2026 · 3.74 · tabla de partidas conocidas
- `hub/partidas_conocidas.json` (21 juegos) + `juegos.saves_of(…, known, prefix, extra_exclude)`: la ficha declara 25 de 30 juegos con marcadores `<dir>`, `<prefix>`, `~` y `exclude` (secretos fuera siempre). Pruebas: `tests/test_v374.py`. Informe: `docs/donde-guardan.md`.
- Falta: Ghost of Sparta PC, Poké Recompiled, GoW PC port, FIFA Street. Siguiente: GameFix lee `saves` (paso 2 del contrato).


## 19-12-2026 · 3.73 · partidas en la ficha compartida
- `juegos.json` lleva `saves` por juego ({portable, paths} relativos a su carpeta); `juegos.saves_of`, `install.launcher_games` ahora trae `preserve` y `portable`. 5 de 30 juegos lo declaran hoy.
- Contrato completo en `gamefix/docs/contrato-partidas.md`. Siguiente: GameFix lee `saves` antes que el `.toml` (paso 2), luego «Partidas» en Steam para los juegos de Forge (paso 3) y copia previa al actualizar (paso 4).
- 3.72 ya está publicada (v3.72); 3.73 está en `dev`, sin publicar.


## 16-12-2026 · 3.72 + dev.258
- Forge › juego instalado › Versiones: fila «Tu copia» (hub.nuevo mio/usar; ForgeCopy.tsx). Enlaza y coloca en la carpeta.
- Visto en la Ally con A Link Between Screens (sin copia en sus carpetas). Sin confirmar: que ese lanzador tome el archivo solo.
- Siguiente: arte completo al instalar desde Forge.

## 16-12-2026 · 3.71
- Los recomps/decomps y ports de consola anotados como «PC» piden copia (agrupar.fix_copy, desde catalog.load). Caso: A Link Between Worlds (3DS).
- Pendiente: desde Forge no se puede enlazar la copia de un juego ya instalado (solo desde la ficha de la app).

## 16-12-2026 · 3.70 + dev.257
- Sin repetidos: repos mudados fuera y copias (mismo port y versión) a «otros». Y en Forge mueve un proyecto a «otros» o lo devuelve (`grouping.local.json`).
- Visto en la Ally: mover y devolver HeyListen (marca de prueba borrada).
- La app respeta lo movido, pero aún no tiene botón para moverlo.

## 16-12-2026 · 3.69 + dev.256
- Dentro de un juego: recomendado / en tu consola / sin comprobar / otros aparatos y mods (agrupar.sections; `hub.explorar ports <id>`).
- Visto en la Ally (Forge) con Majora's Mask y Ocarina of Time. En la app, solo pruebas.
- Pendiente posible: repos movidos salen dos veces (harbourmasters/2ship2harkinian = 2ship2harkinian/…); archivo de correcciones de agrupación.

## 16-12-2026 · 3.67–3.68 (dev)
- 3.67: elegir versión al instalar un juego nuevo (hub/nuevo.py). Primera instalación real desde Forge (Dusklight v2.0.3): corre.
- 3.68: una tarjeta por juego en Explorar (hub/agrupar.py; app y `hub.explorar`). Datos de proyectos en data `project-info.json`, se rehace al actualizar awesome.
- Fallos que ya estaban: test_v292 toque corto, test_v310 toque normal, dos de scroll en test_ui_flow.
- Sin confirmar: la agrupación dentro de la app (solo pruebas); en Forge sí, vista en la Ally.

## 16-12-2026 · 3.66 (rama `dev`; zip dev instalado en la Ally)
- Instalar un juego nuevo sin interfaz: `hub/nuevo.py` (plan, copias, usar), `trabajos` `new <id> <versión>`, servicio `games.new`. Pruebas: tests/test_v366.py.
- Decidido por Carlos: buscar la copia sola; añadir a Steam automático; primera entrega solo builds de Linux con copia sin comprimir.
- Visto con datos reales: casi ningún juego del catálogo trae huella o serial, así que la copia se reconoce por nombre y la confirma la persona.
- Sin confirmar: `games.new` contra el servicio en marcha, una instalación real y el acceso de Steam al terminar.
- Falta: la pantalla en QAM Rail (maqueta en qam-rail/docs/maquetas/instalar.html).

## 16-dic-2026 (rama `dev`, v3.63)
- `hub/trabajos.py`: forgeinatord instala una versión (`games.install`, `games.jobs`). Ensayo en seco con los juegos reales: 14 instalables, 13 sin otra versión de Linux guardada, 1 en Windows.
- Sin probar una instalación real. Falta: botón y progreso en la página de QAM Rail; comprobar en `ping` que el servicio en marcha tiene `games.install` (puede ser uno antiguo).
- Ya fallaban antes: `test_v310::test_un_toque_normal…` y `test_ui_flow::test_scroll_arrastrando…`.

## 16-dic-2026 (rama `dev`, v3.62)
- Instalar versión movido a `hub/instalar.py`, con `tests/test_v362.py` escrito antes. Sin instalar en la Ally.
- Pendiente: forma de llamarlo sin interfaz (descarga y progreso, en forgeinatord) para la página de QAM Rail; versiones de Windows siguen en `ui.py`.
- `test_un_toque_normal_sigue_funcionando` sigue fallando en la Ally también sin estos cambios.

## 16-dic-2026 (rama `dev`, v3.61)
- `hub/versiones.py`: versiones de un juego en JSON para la página dentro de Steam de QAM Rail. Instalada y probada en la Ally.
- Siguiente: sacar de la interfaz el instalar y volver de versión, con pruebas antes.

## 16-dic-2026 (rama `dev`, v3.60)
- Ficha con versión disponible y atención de «abre este juego». Instalada en la Ally; sin confirmar el recorrido desde el Inicio.

## 16-dic-2026 (rama `dev`, v3.59)
- `hub/juegos.py` publica la ficha de juegos para el selector de QAM Rail. Confirmado en la Ally: el zip dev instalado publica la ficha al abrir la app (a los 20 s).
- Pendiente: estado y versión disponible en la ficha; abrir Forgeinator en un juego concreto; Inicio → Taller.

## 13-dic-2026 (rama `dev`, v3.54)
- v3.53: SacredFire (CTR) recibe la carpeta del juego. v3.54: datos ya preparados y enlace duro. Sin confirmar en el equipo.
- Pendiente: marcar como rechazada una copia que el juego no acepta; «añadir desde Descargas»; limpiar copias `.prev`; los enlaces simbólicos ya creados no se convierten solos.

## Dónde estamos (30-nov-2026)
- `main`: v3.26 (el mando responde al abrir desde el QAM). Última release publicada: v3.20.
- Probado en la Ally: controles y mando externo, y juegos lanzados desde QAM.

## Pendientes
0. Temas: los 5 rehechos (Tinta 3.29, Fósforo 3.30, Bloque 3.31, Píxel 3.32, Limpio 3.33), sin publicar ni probar en la Ally. Galería en `~/Games/QAM/_galeria`.
1. Decidir si se publica la v3.26 (llevaría todo lo hecho desde la 3.20).
2. Limpieza de código: `ui.py` (clase de 380 métodos), `ui_detail.draw_detail`, `ui.pump`, `ui_modal.draw_modal`. Antes, pruebas que fijen el comportamiento.
3. `tests/test_v310.py::test_un_toque_normal_sigue_funcionando` falla en la Ally (en CI pasa). Sin diagnosticar.
4. `tests/run_tests.sh` apunta por defecto a la instalación antigua.
5. Tarjeta «Descargas» en QAM Rail.
