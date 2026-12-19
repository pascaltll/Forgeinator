# Análisis de opciones e interfaz (Forgeinator v3.38)

Solo lectura: nada de esto se ha cambiado todavía. Cifras sacadas del código (`hub/ui_settings.py`, `hub/ui_detail.py`, `hub/ui.py`, `hub/ui_home.py`).

## 1. Qué hay hoy

| Zona | Dónde | Tamaño |
|---|---|---|
| 4 pestañas: Inicio, Explorar, Descargas, Ajustes | `ui.py:214` (`TABS`) | — |
| **Ajustes**: 7 categorías, ~68 filas (+ cuadrícula de temas) | `ui_settings.py` (407 líneas) | filas aproximadas: Aspecto ~9 · Al jugar ~8 · Archivos ~11 · Catálogo ~9 · GitHub ~21 · Compilar ~3 · Mantenimiento ~15 |
| «Todos los ajustes» (`adv_open`): lo mismo, seguido | `ui_settings.py:119` | duplica la vista |
| **Ficha del juego**: cabecera + pasos + «AJUSTES DEL JUEGO ›» | `ui_detail.py` (1279 líneas) | ~36 botones propios |
| Apartados de «Ajustes del juego»: JUGAR, ARCHIVOS Y VERSIONES, COMPILAR Y CONTENEDOR, STEAM Y ARTE, DIAGNÓSTICO Y BORRAR | `ui_detail.py:797` | `diagnostico` y `archivos` son los más cargados |
| Menú de pulsación larga de un juego | `ui.py:6275` (`_game_options`) | 4-7 entradas |
| Ventanas emergentes (`modal`) | `ui.py`: 23 de tipo «choice», 3 confirm, 1 picker… | 25 sitios en `ui.py` |
| Opciones guardadas | `config.py` | 29 claves; 6 no tienen fila en Ajustes |

`ui.py` tiene 6942 líneas y mezcla la lógica de casi todas las acciones: cambiar opciones implica tocar ese archivo.

## 2. Problemas encontrados

### A. Lo mismo en varios sitios (y a veces engañoso)
1. **«Consultar GitHub al abrir una ficha»** está en Ajustes → GitHub (`ui_settings.py:353`) y dentro de cada ficha (`ui_detail.py:555`), pero es **el mismo ajuste global** (`fetch_on_open`). En la ficha parece que es solo de ese juego.
2. **«El launcher comprueba al jugar»** igual: global (`launcher_checks`), mostrado en Ajustes (`:355`) y en la ficha (`:557`).
3. **Buscar actualizaciones** aparece en 4 sitios: tarjeta de Inicio, Ajustes → GitHub, «Comprobar al arrancar», y la acción de cada ficha («refrescar versiones»). Antes de la 3.38 ninguna actualizaba; ahora hay dos (`Actualizar todo` en Inicio y en Ajustes).
4. **Actualizar Hub** (`upd`, `updauto`, `chan`) vive en «Mantenimiento», lejos de «GitHub y actualizaciones», donde uno lo buscaría.
5. **Arranque directo / Cómo se abre el juego / Pantalla de carga / Hub al empezar a jugar** son 4 filas que describen **un solo recorrido** (qué pasa al pulsar JUGAR) y se solapan (`ui_settings.py:291-299`); no he comprobado qué combinaciones tienen sentido, hay que verlo antes de fusionarlas.
6. **«Añadir todo a Steam»** está en Ajustes → Al jugar (`:304`), en la pestaña Steam y en cada ficha (STEAM Y ARTE).
7. **Carátulas**: «sincronizadas con Steam» (Al jugar), «descargar faltantes» y las claves de SteamGridDB/TheGamesDB (Archivos), y «Steam y arte» en la ficha: 3 lugares.

### B. Categorías que mezclan cosas
- **Aspecto y control** (`_set_look`): tema, paletas, fondo, accesibilidad, sonidos, vibración, teclado, stick. Son tres asuntos: *cómo se ve*, *accesibilidad*, *entradas/sonido*.
- **GitHub y actualizaciones** tiene 21 filas: actualizaciones + sesión + token + cookies + navegador + zoom del navegador. Solo las 5 primeras son de uso normal; el resto es de quien tiene problemas con la cuota.
- **Mantenimiento** junta actualizar Hub, papelera, pruebas, Doctor, registros, informe y rendimiento.
- **Mis juegos y archivos** mete descargas (simultáneas/conexiones), carátulas y bibliotecas remotas.

### C. Opciones para quien depura, mezcladas con las normales
No son para el uso diario y hoy están al mismo nivel que «Tema»:
`EJECUTAR PRUEBAS DE HUB`, `ÚLTIMO RESULTADO`, `REGISTRAR RENDIMIENTO`, `VER REGISTRO DE HUB`, `REGISTROS DE ARRANQUE`, `COOKIES DE GITHUB` (+ abrir/borrar), `TOKEN`, `COMPATIBILIDAD GRÁFICA DEL NAVEGADOR`, `ZOOM`, `REGISTRO DE PROTON`, `PREPARAR CONTENEDOR`, `COPIAR PROMPT PARA CLAUDE`, `CLAUDE CODE LOCAL`, `INFORME DE PORT`.

### D. Ficha del juego sobrecargada
- La ficha tiene la cabecera, los **3 pasos** (archivo → instalar → jugar) y debajo un botón enorme «AJUSTES DEL JUEGO ›» que abre **otra pantalla con 5 apartados**. Para tareas sencillas (cambiar el ISO, elegir otra versión) hay que llegar hasta ahí.
- **«ARCHIVOS Y VERSIONES»** junta dos cosas distintas: *qué archivo/ISO usa* y *qué versión del port está instalada* (más Quiver, congelar, definir repositorio, refrescar).
- **«DIAGNÓSTICO Y BORRAR»** es el apartado más largo (`ui_detail.py:644` en adelante): historial, exportar, registro de Proton, preparar contenedor… y **BORRAR** al lado. Un botón destructivo no debería compartir sitio con herramientas de diagnóstico.
- Los botones mezclan tamaños de letra (15-26 px) y etiquetas muy largas («VER EL REGISTRO DEL ÚLTIMO ARRANQUE FALLIDO · 13/12 01:52», «BUSCAR EN QUIVER (build de Linux con SHA-256 verificado)»).
- **Mayúsculas y «·»** por todas partes: cuesta leer la jerarquía.

### E. Opciones sin explicación o con nombre poco claro
- `STICK IZQUIERDO PARA NAVEGAR`, `VOLUMEN DE LOS SONIDOS` y `COMPATIBILIDAD GRÁFICA DEL NAVEGADOR` no llevan descripción.
- «MODO LIGERO» y «MODO DE ENERGÍA» se parecen; «Movimiento reducido» y «Modo ligero» también.
- `AL RECONOCER TU ARCHIVO` y `COMPLEMENTOS` no dicen qué hacen sin entrar.

### F. Claves guardadas sin fila
`arch`, `auto_libcwd`, `delete_archive`, `extract_to_library`, `long_press`, `sound_volume`/`sounds` (sí tienen fila indirecta), `perf_log`. `delete_archive` y `extract_to_library` (qué hacer con el archivo tras reconocerlo, `ui_files.py:12,42`) no tienen fila en Ajustes; «AL RECONOCER TU ARCHIVO» puede cubrirlas, sin comprobar.

## 3. Propuesta

### 3.1 Ajustes: de 7 categorías a 5, con «Avanzado» aparte
| Nueva categoría | Contiene | Sale de |
|---|---|---|
| **Aspecto** | tema, paleta, fondo, modo ligero | Aspecto y control |
| **Accesibilidad y controles** | movimiento reducido, alto contraste, texto grande, sonidos + volumen, vibración, teclado, stick | Aspecto y control |
| **Al jugar** | UN solo interruptor «Cómo se abre» con 3 valores (ver 3.3), modo de energía, Proton por defecto, Hub al empezar a jugar | Al jugar |
| **Juegos y actualizaciones** | carpeta de ROMs, descargas, **Actualizar todo**, comprobar al arrancar, congelar (explicado), carátulas y claves | Archivos + GitHub (5 primeras) + Mantenimiento («Actualizar Hub») |
| **Catálogo** | buscar/añadir, importar, servidor | igual |
| **Avanzado** (oculto tras «Mostrar opciones avanzadas») | sesión/token/cookies de GitHub, navegador, compilar, pruebas, Doctor, registros, rendimiento, informe, papelera, canal | GitHub (resto), Compilar, Mantenimiento |

Resultado: lo que usa cualquiera cabe en 4 pantallas cortas; lo que usa quien depura queda en una sola, con aviso.

### 3.2 Quitar / esconder
- **Quitar de Ajustes** el «Todos los ajustes» (`adv_open`): con «Avanzado» ya no hace falta una segunda vista del mismo contenido.
- **Quitar de la ficha** los dos botones que repiten ajustes globales (`g_fetch`, `g_lchk`), o rotularlos «(todos los juegos)». Recomendado: quitarlos de la ficha.
- **Esconder en Avanzado:** `COOKIES`, `TOKEN`, `ZOOM/COMPATIBILIDAD DEL NAVEGADOR`, `PRUEBAS`, `RENDIMIENTO`, `COPIAR PROMPT PARA CLAUDE`, `CLAUDE CODE LOCAL`, `INFORME DE PORT`.
- **Fusionar:** «Arranque directo» + «Cómo se abre» + «Pantalla de carga» en un único selector (3.3).
- **Dar fila** a lo que hoy es invisible, solo si merece la pena: `delete_archive` («Borrar el zip tras instalar»). El resto de claves sin fila se dejan como están.

### 3.3 Un solo recorrido para JUGAR
Hoy: 4 interruptores independientes. Propuesta: una fila **«Al pulsar JUGAR»** con tres opciones claras, y los detalles dentro:
1. **Por Steam (recomendado):** big picture con nombre y arte; pantalla de carga activada.
2. **Directo desde Hub:** sin pasar por Steam ni por el launcher.
3. **Con la pantalla del launcher:** muestra novedades y cuenta atrás.
Más «Cerrar Hub al empezar» como fila aparte.

### 3.4 Ficha del juego
1. **Quitar el paso intermedio:** el apartado «JUGAR» y «ARCHIVOS» salen a la ficha como secciones plegables (archivo/ISO, versión instalada, cambiar versión), sin entrar a «Ajustes del juego».
2. **Partir «Archivos y versiones»** en **Archivo** y **Versión** (con Quiver, congelar y refrescar dentro de Versión).
3. **Partir «Diagnóstico y borrar»:** **Diagnóstico** (historial, exportar, registros) y **Borrar** al final de la ficha, en rojo y con confirmación.
4. **Ocultar** COMPILAR Y CONTENEDOR salvo juegos que compilan (hoy ya se filtra por repo/tipo; mantenerlo).
5. **Etiquetas cortas** (máx. ~28 caracteres) con la explicación en una segunda línea más pequeña, no «A · B · C» en el mismo botón.
6. **Una sola escala de letra** para botones (tres tamaños: normal, principal, secundario).

### 3.5 Menú de pulsación larga
Hoy: JUGAR/INSTALAR, ACTUALIZAR A…, ABRIR LA FICHA, HISTORIAL, EXPORTAR DIAGNÓSTICO, PÁGINA DEL PROYECTO. Propuesta: **JUGAR · ACTUALIZAR · FICHA · CONGELAR/DESCONGELAR · BORRAR…**; el historial y el diagnóstico pasan a la ficha.

### 3.6 Código (para que cambiar esto sea barato)
- Sacar de `ui.py` las acciones de Ajustes (`toggle_*`, `cycle_*`) a `hub/ui_settings_actions.py`, y declarar las filas en una **tabla** (`(id, categoría, etiqueta, valor, acción, descripción, avanzada)`) en lugar de llamadas `act_row(...)` sueltas. Así mover o esconder una opción es cambiar una línea, y una prueba puede comprobar que ninguna está duplicada ni sin descripción.
- Cada apartado de la ficha pasa a su propio método (`_tab_archivo`, `_tab_version`…) en lugar de una cadena `if tab == … elif …` de ~900 líneas dentro de `draw_detail`.

## 4. Orden de trabajo sugerido
1. **Fase 1, sin riesgo:** quitar duplicados de la ficha (A1, A2), añadir descripciones que faltan (E), «Avanzado» en vez de «Todos los ajustes». *~1 versión.*
2. **Fase 2:** reordenar Ajustes en las 5 categorías y fusionar el recorrido de JUGAR (3.3). Requiere migrar tres claves (`direct_play`, `play_via_steam`, `steam_splash`) a un valor único; se mantiene la lectura de las antiguas. *~1 versión.*
3. **Fase 3:** rehacer la ficha (3.4) y el menú largo (3.5). Es lo más grande y lo que más se nota; conviene hacerlo con capturas en los 5 temas (`tools/bench_ui.py` y la galería).
4. **Fase 4:** tabla de ajustes y partir `draw_detail` (3.6), con pruebas que fijen el comportamiento antes de mover nada.

## 5. Lo que necesito que decidas
1. ¿Las opciones de depuración (pruebas, cookies, token, rendimiento, Claude local) las escondemos en «Avanzado» o las quitamos del todo?
2. ¿Los tres modos de JUGAR (3.3) te parecen bien, o prefieres otro reparto?
3. ¿La ficha: secciones plegables en una sola pantalla (3.4) o mantener la pantalla aparte «Ajustes del juego» pero con apartados mejor partidos?
4. ¿Empiezo por la Fase 1 y la pruebas en la Ally antes de seguir?
