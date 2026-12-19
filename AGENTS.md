# Forgeinator — guía para agentes y colaboradores

Catálogo, descargas e instalador de ports/recomps con interfaz en pygame, pensado para Steam en Modo Juego (táctil y mando).
Repo `pascaltll/Forgeinator`. Se trabaja en la rama **`dev`**; `main` es lo que se publica. Responde en español.

Lee también: `HANDOFF.md` (estado y pendientes), `docs/MAPA.md` (qué hace cada módulo), `docs/PROTOCOL.md`, `docs/PLUGINS.md`, `CONTRIBUTING.md`.

## Comandos
- Fluidez: `python3 tools/bench_ui.py --datos-reales` (seguro en la consola: sin pantalla ni procesos reales); `--perfil` dice qué función tarda. Compara antes y después de tocar algo que se dibuje.
- Pruebas: `SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy HUB_NOUPDATE=1 python3 -m pytest tests -q -p no:cacheprovider`
- `tests/run_tests.sh` busca por defecto `~/Games/recomp-hub`: pásale `HUB_SRC="$PWD"` para probar este código.
- Ejecutar desde el código: `python3 main.py`. Zips: `python3 tools/make_release.py --out dist [--dev]`.

En una consola (Ally, Deck) no ejecutes `tests/test_temas_y_fuzz.py` ni la suite entera: el fuzz pulsa de todo y llegó a cambiar la sesión real (30-nov). Déjalo para GitHub Actions.

## Versiones
- `VERSION` y `hub/__init__.__version__` coinciden. Cada versión: entrada al final de `CHANGELOG.md` y prueba `tests/test_vXYZ.py`.
- Una etiqueta `vX.YZ` publica una release estable (la reciben los usuarios): solo con permiso, desde `main`.
- La versión dev no se publica: zip con `--dev`, se instala desde QAM Rail («Instalar desde .zip») y queda en `~/homebrew/qam-apps/forgeinator-dev`.

## En el equipo
- Biblioteca `~/.local/share/forgeinator`; ajustes `~/.config/forgeinator/<canal>`; registro `~/.local/state/forgeinator/<canal>/hub.log`.
- La instalación antigua está archivada en `~/Games/QAM/_archivo/recomp-hub-antiguo` (comparte archivos enlazados con la biblioteca). En `~/Games/recomp-hub` solo quedan los lanzadores de God of War PSP.

## Reglas
- Nunca borres archivos del usuario: apártalos o respáldalos.
- No subas datos, claves, cookies ni registros. El repositorio es público.
- Desde la v3.29 hay 5 temas (Limpio, Tinta, Fósforo, Bloque, Píxel); los retirados se redirigen al más parecido (`themes_fam.RETIRED`). Cada uno debe tener identidad propia (forma, textura, letra), no solo otra paleta.
- `hub/themes/catalog_data.py` es una foto de `themes_fam.py`: si cambias un tema, regénérala (la prueba `test_v329` comprueba que coinciden).
- No reinicies Steam, Decky ni el equipo sin preguntar. Nunca `systemctl restart plugin_loader` (duplica plugins y agota la memoria).
- Lo no comprobado en el equipo se dice como «sin confirmar».

## Cosas aprendidas
- Tinta (v3.29) dibuja a mano con `hub/sketch.py` cuando el tema trae `SKETCH`: papel (`PAPER`: dots/lines/plain), contornos de pluma, tramas y subrayados. Idea tomada de Ink Journal (Obsidian, MIT), sin su código.
- Gamescope: `GAMESCOPE_FOCUSED_APP` 769 es la interfaz de Steam. `xprop -spy` puede dar lecturas a medias, y abierto desde el QAM la primera es la de Steam; la referencia es la ventana propia (v3.26).
- No uses `pygame.display.get_wm_info()`: cerraba Hub con «Segmentation fault» (v3.26 → v3.27).
- El primer fotograma de cada pestaña se suaviza preparando sus datos con la interfaz quieta (`UI._prewarm_tasks`, v3.35): si una pestaña nueva tiene trabajo caro de primera vez, añádelo ahí.
- Carátulas Steam ⇄ Forgeinator: `hub/steamart.py` (v3.36). Steam guarda el arte de los accesos en `userdata/*/config/grid/` (`<appid>p`, `<appid>`, `_hero`, `_logo`, `_icon`); lo apartado va a `art/.steam-anterior/`.
- Los juegos se lanzan por Steam pidiéndoselo a QAM Rail (`hub/qamlink.py`, socket `qam-rail.sock`; QAM Rail 0.54.0-dev.162 o posterior).
