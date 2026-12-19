# Mapa de módulos

Primera línea de la documentación de cada módulo.

| Módulo | Qué hace | Líneas |
|---|---|---|
| `__init__.py` | — | 1 |
| `a11y.py` | Accesibilidad y nivel de calidad (v3.09, tanda 1 de temas). Funciones puras sobre el dict de tema que dibuja el Hub. | 105 |
| `artgen.py` | Arte propio para Steam y para el launcher a partir de un fondo (wallpaper) que tú elijas. Solo pygame, sin dependencias. | 105 |
| `artsrc.py` | Fuentes de carátulas intercambiables para el selector de arte: «sgdb» (SteamGridDB, con clave) y «libretro» (libretro-thumbnails, sin cuenta ni clave). | 260 |
| `auth.py` | Credenciales de GitHub (token de acceso). Se guardan en ~/.config/recomp-hub/credentials.json (fuera del proyecto, así no se suben a git) con permisos 600 (solo tu usuario; NO cifrado). | 87 |
| `build.py` | Compilar un port desde el código: clonar el repo (git) y compilar, normalmente dentro de un distrobox (p. ej. fedora). | 189 |
| `buildlog.py` | Registro local de compilaciones (data/buildlog.jsonl) y estadística de los parámetros más usados. | 67 |
| `buildplan.py` | Plan de compilación a partir de lo que el propio repo explica (README, BUILDING.md…), sin IA. | 308 |
| `catalog.py` | Catálogo de juegos: seed propio + listas importadas (formato apps.json de GithubLauncher/Quiver y similares) + tus entradas. | 305 |
| `catalogjobs.py` | Trabajos de descarga que gestiona el daemon de catálogo, con la misma forma que downloads.Download para reutilizar la fila de DESCARGAS. | 247 |
| `catalogservice.py` | Cliente JSON-RPC 2.0 del daemon local de catálogo (http://localhost:8765/rpc). Solo biblioteca estándar. | 235 |
| `channel.py` | v3.15 · Canales estable y dev conviviendo, y dónde vive cada cosa. | 335 |
| `cmdjob.py` | Trabajo genérico en segundo plano (varias órdenes seguidas) con el mismo contrato que build.BuildJob, para verse en DESCARGAS. | 118 |
| `config.py` | Rutas y ajustes de Forgeinator. Instalación antigua: todo en <programa>/data. Con canal (v3.15): ver hub/channel.py. | 100 |
| `covers.py` | Descarga de carátulas para todo el catálogo (SteamGridDB y, para juegos de consola, libretro-thumbnails). Se guardan en data/covers/<id>.<ext>; | 177 |
| `diag.py` | Exportar diagnóstico de UN juego (v2.81): un solo archivo `~/diag-<id>.md` con todo lo necesario para ver por qué no arranca o se queda en negro, | 95 |
| `directplay.py` | v3.10 · Arranque directo de los juegos (sin la pantalla previa del launcher: comprobación de actualizaciones, novedades y cuenta atrás). | 109 |
| `discid.py` | ID de un disco (ISO): PSP → PSP_GAME/PARAM.SFO (DISC_ID); PS2/PS1 → SYSTEM.CNF. Recorre el sistema de archivos ISO 9660, así que no depende | 81 |
| `dlwatch.py` | Vigila las carpetas de descargas del navegador (el de Steam, Firefox, Chromium…): detecta cuándo EMPIEZA una descarga (archivo .crdownload/.part/.tmp | 94 |
| `doctor.py` | Doctor: comprobaciones rápidas de los problemas que ya nos han dado guerra. Cada una devuelve (estado, texto, pista) | 107 |
| `downloads.py` | Gestor de descargas propio (estilo Motrix): cola, varias conexiones por descarga, pausa/reanudar, | 386 |
| `esde.py` | Guardar tu juego en TU biblioteca estilo ES-DE: <raíz>/roms/<sistema>/archivo. Los nombres de sistema (psx, ps2, gc, n64…) salen de la lista oficial de ES-DE | 136 |
| `fonts.py` | Tipografías que un tema puede traer de fuera (v2.31). Se bajan UNA vez de google/fonts en GitHub (licencia OFL) a data/fonts/ y, mientras | 89 |
| `formats.py` | Variantes de formato de TU copia del juego: comprimidos (zip/7z/rar), CHD, RVZ/WIA… Hub prepara una versión «llana» (iso/bin/cue…) | 163 |
| `gamecfg.py` | Ajustes por juego sobre su games/<id>.toml del launcher unificado (editar con marcadores, con copia .hub-bak y validando con tomllib): | 202 |
| `gamedict.py` | Diccionario proyecto → juego (v1.85). Sirve para que buscar «ship» encuentre Ocarina of Time o «bt4» el Tenkaichi 4. | 106 |
| `gamepad.py` | Mando vía evdev (/dev/input/event*), igual que los updaters actuales. | 73 |
| `ghapi.py` | API de GitHub para buscar/inspeccionar repos y para iniciar sesión (device flow). Usa el token guardado si lo hay. | 170 |
| `ghcookies.py` | Cookies de GitHub exportadas del navegador (Cookie-Editor / EditThisCookie, JSON). Se filtran a las imprescindibles de sesión y se guardan: | 84 |
| `ghstats.py` | Contador de peticiones a GitHub y estado de la cuota (cabeceras X-RateLimit-*). Sirve para saber si el token se envía, cuántas llamadas hace Hub | 92 |
| `github.py` | Releases de GitHub y elección del asset adecuado. Caché en data/cache/gh (15 min) y token opcional (GITHUB_TOKEN). | 230 |
| `gsfocus.py` | Quién tiene el foco en Gamescope: lee GAMESCOPE_FOCUSED_WINDOW/APP de la ventana raíz con un único `xprop -spy` (si falla, consulta cada 1 s). | 126 |
| `haptic.py` | Vibración de los mandos (v2.85): un golpecito al mantener pulsado un juego. Usa los mandos que Hub ya tiene abiertos (SDL), así que no abre nada nuevo | 28 |
| `history.py` | Historial por juego (v2.79): en qué configuración funcionó cada cosa y en cuál falló. | 175 |
| `hubbrowser.py` | Navegador propio de Hub (browser/hub_browser.py, Qt WebEngine): instalación y lanzamiento. | 82 |
| `icons.py` | Iconos de interfaz de Lucide (lucide-icons/lucide, licencia ISC): PNG blancos de 160 px en assets/icons/, teñidos y escalados bajo demanda. | 35 |
| `indexers.py` | Indexador del catálogo público «awesome-decomp-games» (data/games.json) → data/imports/00-awesome-decomp.json. | 126 |
| `install.py` | Instalar un port descargado: extraer (zip/tar/AppImage), localizar el ejecutable y generar games/<id>.toml | 838 |
| `launchlog.py` | Registro de arranques: qué pasó cuando pulsas JUGAR y el juego no abre. | 258 |
| `launchwatch.py` | Vigía de un arranque pedido a Steam (v2.30). Cuando JUGAR pasa por el acceso de Steam, Hub se cierra y no ve la salida del juego: | 84 |
| `layoutdump.py` | Descripción EN TEXTO de cómo se ve una pantalla de Hub a un tamaño dado (para pegarla en el chat sin capturas). | 100 |
| `lcheck.py` | v2.48: interruptor global de la comprobación de actualizaciones que hace el LAUNCHER al abrir cada juego (una consulta a GitHub por arranque). | 63 |
| `library.py` | Biblioteca local: carpetas vigiladas e identificación de archivos por nombre/serial/tamaño/SHA-1/CRC32. | 317 |
| `logrot.py` | v3.14: tope de hub.log durante la sesión. bin/hub lo rota al arrancar (> 1 MB → hub.log.old), pero en una sesión larga las compilaciones | 40 |
| `logview.py` | Limpieza de registros para verlos (v2.88): quita los códigos de color (ESC[32m…) y, si se pide, el ruido que no ayuda a diagnosticar. | 37 |
| `nethttp.py` | Descargas HTTP con tolerancia a VPN/redes raras (v2.77), usadas por SteamGridDB y las demás fuentes de arte. | 148 |
| `osver.py` | Versión de Linux y versión de Windows (Proton) del MISMO juego, dentro de su carpeta: | 1066 |
| `ownwine.py` | v2.40 · «Wine propio»: abrir la versión de Windows con un Wine compilado por ti (ruta + prefijo + DLL de DXVK/VKD3D), sin Proton. | 363 |
| `peek.py` | Mirar dentro de un .zip sin descargarlo entero: se lee solo su directorio central con peticiones HTTP «Range» (unos pocos KB). | 64 |
| `perf.py` | Sonda de rendimiento de la interfaz (apagada por defecto). Se activa en AJUSTES → «Registrar rendimiento» o con HUB_PERF=1. | 113 |
| `platformart.py` | Logos de plataforma (PRO100BYTE/console-logos, licencia MIT del repositorio; los logos son de sus marcas). Vienen ya incluidos en assets/platform-logos/ | 98 |
| `playdirect.py` | v3.10 · Arranque directo: abre un juego del launcher SIN su pantalla (comprobación de actualizaciones, novedades, cuenta atrás). | 57 |
| `plugins.py` | v3.25 · Complementos (plugins) de Forgeinator: conectores instalables desde un zip. | 424 |
| `port.py` | Portar a Linux un repo que solo trae código/builds de Windows, con ayuda de una IA. | 314 |
| `power.py` | Energía del equipo (ROG Ally / portátiles): TDP actual, batería y consumo, leídos de /sys sin permisos especiales. | 93 |
| `proctree.py` | Detener un proceso Y todo lo que lanzó (v2.81). Antes «CANCELAR» una compilación solo enviaba SIGTERM al proceso directo (bash/distrobox) y | 40 |
| `qamlink.py` | v3.17 · Enlace con QAM Rail: atajos de Steam automáticos para los juegos. | 115 |
| `quiversrc.py` | Cliente de SOLO LECTURA de la API pública de Quiver (https://api.quiverlauncher.com/api/v1), como un indexador más de Hub. | 231 |
| `received.py` | Archivos que YA recibiste por un navegador (zip/7z/rar/iso/rom…): listarlos, descomprimirlos, moverlos a la carpeta del proyecto, | 119 |
| `recipes.py` | Recetas «compilar en contenedor»: proyectos que hay que compilar (y a veces instalar paquetes) y que en Bazzite no queremos instalar en el sistema. | 372 |
| `recompsite.py` | Lector de recomplauncher.com (catálogo público de ports de PC): sitemap.xml -> /game/<slug> -> repo de GitHub. | 100 |
| `remote.py` | v3.22 · Bibliotecas remotas (E5a): explorar y descargar ROMs de un servidor WebDAV, SMB, SFTP, FTP o de cualquier remoto de rclone. | 380 |
| `report.py` | v3.24 · E3: informes de error y sugerencias. | 303 |
| `roms.py` | Tu colección de ROMs/ISOs ya existente (p. ej. ~/Nextcloud/Emulation/roms/<plataforma>/…): se indexa y se cruza con lo que pide cada port. | 319 |
| `selfupdate.py` | Actualización de Hub desde zip: sondeo (¿hay una versión nueva en ~/Games/actualizaciones?) y aplicación + reinicio. | 46 |
| `service.py` | v3.23 · forgeinatord (E5b): el servicio de descargas de Forgeinator, sin ventana. | 402 |
| `sfx.py` | Sonidos de la interfaz, sintetizados por código (sin archivos, sin copyright): clics muy cortos, suaves y con el tono subiendo un poco al moverse, | 146 |
| `sgdb.py` | SteamGridDB para elegir el arte a mano (el launcher con --art toma siempre el primer resultado). | 138 |
| `steamlib.py` | Accesos de Steam de tus juegos (shortcuts.vdf, formato binario) para abrir un juego «como él mismo» en Big Picture: | 154 |
| `steamsetup.py` | Pasar de Big Picture/Game Mode al escritorio para aplicar los cambios a Steam, y volver. | 107 |
| `tdpctl.py` | Pedir un TDP a «Panel de Control» (plugin de Decky de Hooandee, GPL-3.0) desde fuera de Steam, para la prueba de rendimiento por TDP. | 166 |
| `themes_fam.py` | Familias de temas (v2.38). Un TEMA es una temática (estructura, tipografía, sonido, forma del Inicio); cada tema ofrece varias PALETAS | 190 |
| `trash.py` | Papelera de Hub: «borrar» MUEVE a ~/Games/.papelera-hub/<operación>/ (recuperable); solo se borra de verdad al vaciarla. | 178 |
| `ui.py` | Interfaz SDL (pygame-ce) de Forgeinator (antes Recomp Hub): táctil primero + mando completo. Modo inmediato con navegación espacial por foco. | 6582 |
| `ui_detail.py` | Ficha de un juego y página del repositorio. Parte de la clase UI (hub/ui.py) separada en su propio archivo: los métodos usan los mismos nombres globales | 1275 |
| `ui_downloads.py` | Descargas: tarjetas de progreso y archivos recibidos. Parte de la clase UI (hub/ui.py) separada en su propio archivo: los métodos usan los mismos nombres globales | 221 |
| `ui_explore.py` | Explorar: consolas, lista de juegos y búsqueda. Parte de la clase UI (hub/ui.py) separada en su propio archivo: los métodos usan los mismos nombres globales | 484 |
| `ui_files.py` | Tu archivo del juego: reconocerlo, extraerlo y guardarlo en tu biblioteca ES-DE. Parte de la clase UI (hub/ui.py) separada en su propio archivo: los métodos usan los mismos nombres globales | 167 |
| `ui_fx.py` | Efectos de la interfaz (v2.32): fondo animado por tema, destello al pulsar, halo del foco y salto del icono al cambiar de sección. | 358 |
| `ui_home.py` | Inicio: héroe «Continuar», dónde están tus archivos, plataformas y tus juegos. Parte de la clase UI (hub/ui.py) separada en su propio archivo: los métodos usan los mismos nombres globales | 207 |
| `ui_homes.py` | Inicio con disposición propia por tema (v2.37). Cada tema elige cómo se representan «Tus juegos» con THEMES[...]["HOME"] (y HOMEV, la variante): | 427 |
| `ui_modal.py` | Ventanas modales: confirmar, elegir, teclado, archivos, registros. Parte de la clase UI (hub/ui.py) separada en su propio archivo: los métodos usan los mismos nombres globales | 365 |
| `ui_plugins.py` | v3.25 · Zona de complementos (Ajustes › Archivos › Complementos): instalar desde un zip, activar, desactivar, ver detalles y quitar | 90 |
| `ui_recipes.py` | Compilar para Linux en un contenedor (distrobox) y elegir dónde se ejecuta (sistema / contenedor). Parte de la clase UI (hub/ui.py); ver _adopt. | 682 |
| `ui_remote.py` | v3.22 · Bibliotecas remotas (WebDAV, SMB, SFTP, FTP, remotos de rclone, carpetas montadas): añadir, explorar por sistema y bajar | 220 |
| `ui_report.py` | v3.24 · E3: «Informe de error» y «Sugerencia» desde Ajustes › Mantenimiento. Vista previa (ya con los secretos tapados) en el visor de | 76 |
| `ui_settings.py` | Ajustes (y su sección Avanzado). Parte de la clase UI (hub/ui.py) separada en su propio archivo: los métodos usan los mismos nombres globales | 404 |
| `juegos.py` | v3.59 · Ficha compartida de los juegos instalados (juegos.json) que lee QAM Rail. | 110 |
| `versiones.py` | v3.61 · Versiones de un juego en JSON, sin interfaz (para QAM Rail). | 40 |
| `instalar.py` | v3.62 · Instalar una versión sin interfaz: decidir, encolar y terminar la instalación. | 90 |
| `trabajos.py` | v3.63 · Instalar una versión sin interfaz, dentro de forgeinatord. | 190 |
