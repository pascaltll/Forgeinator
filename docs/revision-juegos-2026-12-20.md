# Revisión juego por juego · 2026-12-20 (Forgeinator dev 3.77/3.78, solo lectura)

Comprobado en la Ally: carpeta, ejecutable, versión del archivo contra la de la ficha, acceso de Steam, imagen de fondo, diagnóstico de arranque (`launchlog.diagnose`: binario, permisos, bibliotecas con `ldd`), historial y partidas.
**No se lanzó ningún juego** (lo que no se ha jugado queda «sin confirmar»).

## Bien (sin avisos)
Ghost of Sparta (Windows, `Sparta.exe` presente), Final Bout, Toy Story 2, GoW 2 HD, Poké Recompiled, ALBS, Banjo (Lighthouse), Bomberman 64, BT3 latino y original, BT4, Downhill Revived, El Chavo Kart, FIFA Street, GoW nativo, GoW PSP, GoW3, GTA VCS, Hercules, NFSMW recompiled, NGB, OCTR (nueva), Quest 64, Silent Hill, Twilight Princess (Dusklight). Todos: carpeta, ejecutable con permiso, sin bibliotecas que falten, acceso de Steam y ficha.

## Con aviso
| Juego | Qué pasa | Gravedad |
|---|---|---|
| `ctr-nitrofueled` / `octr-nitrofueled-pc` | Mismo repo, dos entradas. La vieja (v0.8.1, 23 GB) tiene los datos y las partidas (`savedata/`) pero **no tiene acceso de Steam**; la nueva (v0.9.9, 1,5 GB) lleva el acceso y está **vacía** (sin `CUSA13795`, sin `savedata`). Al jugar la nueva se empieza de cero. | Alta (decisión del usuario) |
| Ghost of Sparta | La actualización del 16-12 falla («el paquete de Windows no trae un .exe reconocible»); la instalación sigue intacta. El `.toml` aún guarda `asset = "ffmpeg-7.1.5.tar.xz"` y `linux/` es el código de ffmpeg: restos de una instalación Linux mal elegida. | Media |
| `ctrnative`, `ctr-native-beta`, `lcs`, `nfsmw`, `gow-pc-port` | Compilados desde fuente: su `version_file` apunta a un archivo que no existe → Forge no muestra versión. | Baja |
| `ctr-nitrofueled` | Imagen de fondo del `.toml` apunta a un archivo que no existe. | Baja |
| `ctrnative`, `gta-vcs-recomp`, `fifa-street-pc-port`… | Historial con muchos «fallo» («código desconocido»): el vigía marca fallo si el juego se cierra antes de 25 s de abrirse vía Steam; no distingue «se cerró solo» de «lo cerré yo». | Baja |
| `_template.toml` | Contaba como juego (arreglado en 3.78). | Baja |

## Prueba de arranque real (2026-12-20, por el acceso de Steam)
Cada juego se lanzó como lo hace Forge (`steam://rungameid`), se dejó 25–60 s, se comprobó que seguía vivo y con CPU, y se cerró solo lo lanzado. **Los 30 juegos con acceso de Steam abrieron y aguantaron.** Esto no prueba que se pueda jugar (no vi la pantalla del juego: la captura sale negra), solo que arrancan y no se caen.

| Resultado | Juegos |
|---|---|
| Corre el juego (CPU del propio ejecutable) | Banjo (Lighthouse), Ghost of Sparta, GoW PC port, ALBS, Bomberman 64, Ninja Gaiden, Dusklight (Twilight Princess), El Chavo Kart, Quest 64, NFSMW y NFSMW recompiled, GoW3, GoW PSP, Silent Hill, BT3 (original y latino), BT4, CTR (native y beta), LCS, Toy Story 2, Final Bout, GoW2 HD, Poké Recompiled |
| Abre su **lanzador** y espera a que pulses jugar | FIFA Street (`restreet-launch`), GoW nativo (gow-launcher/distrobox), Downhill Revived, OCTR Nitro-Fueled |
| **Pide el disco** y se queda esperando | Hercules: su `game.toml` apunta a `disc/Disneys Hercules Action-Spiel (Germany).cue` (disco alemán SCES-00893) y no existe la carpeta `disc/`; solo hay el disco USA. Sin el alemán no pasa de ese diálogo (`zenity`) |
| Poco sospechoso | GTA VCS: solo hilo principal con 3 s de CPU en 25 s, parece parado en una pantalla de carga o menú (sin confirmar) |

Datos que salieron de la prueba: Ghost of Sparta guarda en `AppData/Roaming/Sparta/UCES01401` del prefijo (README) y Poké Recompiled en `<dir>/partidas` (su script); ambos añadidos a la tabla en 3.79. Siguen sin ruta conocida GoW PC port y FIFA Street (hay que jugar y guardar).
