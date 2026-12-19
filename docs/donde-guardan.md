# Dónde guarda las partidas cada juego instalado (explorado el 19-12-2026)

Origen: carpetas reales del equipo (ROG Ally), README de cada proyecto (los locales y los públicos de GitHub) y su
changelog. **«Disco»** = lo vi en archivos reales; **«README»** = lo dice el proyecto pero aún no hay partidas en el equipo;
**«?»** = no se sabe todavía. `<dir>` = la carpeta del juego (`install_dir`), `~` = tu carpeta personal.

## Resumen
- De 30 juegos, **27 tienen sitio conocido** (19 comprobados en el disco o con README claro y 8 por README sin partidas todavía, como FIFA Street y GoW 2 HD, que no se han jugado). **3 quedan sin saber**: Ghost of Sparta PC, GoW PC port y Pokémon Recompiled.
- Las partidas están en **cuatro sitios distintos**, no solo dentro del juego: (1) en `<dir>/…`, (2) en `~/.config/<juego>` o `~/.local/share/<juego>`, (3) dentro de un **prefijo de Proton/Wine** (`proton-prefix/drive_c/users/steamuser/AppData/Local/…`), que puede estar **fuera** de `<dir>` (junto a él), y (4) dentro de un archivo del propio juego.
- Un mismo juego cambia de sitio según corra **nativo o con Proton** (Quest 64: README dice `~/.config/Quest64Recompiled/saves`; aquí corre con Proton y vive en su prefijo).
- Por eso las rutas relativas a `<dir>` (contrato 3.73) no bastan: hacen falta también `~/…` y el prefijo.

## Tabla
| Juego (id) | Dónde | Cómo se sabe |
|---|---|---|
| Dragon Ball Z Budokai Tenkaichi 3 (`bt3-*`) | `<dir>/saves` | ya declarado |
| Crash Team Racing (`ctr-*`) | `<dir>/memcards` | ya declarado |
| God of War III (`gow3`) | `<dir>/savedata` | ya declarado |
| DB Final Bout (`db-final-bout-recomp`) | `<dir>/saves` (`card1.mcd`, `card2.mcd`) | disco |
| Toy Story 2 (`toystory2recomp`) | `<dir>/saves` (tarjetas y estados `.pst`) | disco |
| Hercules (`hercules-recompiled`) | `<dir>/saves` | README («Saves land in saves/») |
| DBZ Budokai Tenkaichi 4 (`dbz-bt4…`) | `<dir>/saves/card1/…` (tarjeta PS2) | disco |
| El Chavo Kart (`el-chavo-kart-recompiled`) | `<dir>/user_data/<id>/profile` (no `cache/`, no `settings.toml` si se quiere solo partidas) | disco |
| NFS Most Wanted recompilado (`nfsmw-recompiled`) | `<dir>/data/saves` (`actual` y `anterior`) | disco |
| NFS Most Wanted Speedbreaker (`nfsmw`) | `<dir>/data/save` | disco |
| Silent Hill (`silenthill-…`) | `<dir>/gamedata/save` (`0.MCD`, `8.MCD`) | disco + changelog |
| Ninja Gaiden Black (`ngbrecomp`) | `<dir>/userdata/game/SaveData`, `userdata/UserData`, `userdata/TitleData` (**no** `Partition*.img`: 750 MB de contenido; no `log.txt`) | disco |
| LCS (`lcs`) | `<dir>/lcs/game/PSP/SAVEDATA/<id>` (ya dentro de su `preserve`) | disco |
| ALBS (`albs`) | `<dir>/user` (ahí van partidas, ajustes, mods y registros) | README |
| GoW 1 nativo (`gow-native-pc`) | `<dir>/data/gow1/discs/usa/Mcd001.ps2` (tarjeta de 8 MB) + copias en el lanzador; ajustes en `~/.config/gow-native-pc` | disco + docs |
| Banjo-Kazooie Lighthouse (`banjokazooie-lighthouse`) | `~/.local/share/lighthouse/saves` (también `lighthouse.cfg.json`) | disco |
| Bomberman 64 (`bomberman64-…`) | `~/.config/BM64Recompiled/saves` (+ `controls.json`, `general.json`…) | README + disco (ajustes) |
| Quest 64 (`quest64-…`) | con Proton: `<dir>/proton-prefix/drive_c/users/steamuser/AppData/Local/Quest64Recompiled/saves`; nativo: `~/.config/Quest64Recompiled/saves` | README + disco |
| Dusklight / Twilight Princess (`…dusklight`) | `~/.local/share/TwilitRealm/Dusklight/USA/Card A/*.gci` (+ `achievements.json`, `config.json`) | disco |
| GTA Vice City Stories (`gta-vcs-recomp`) | `~/.local/share/VCSRecomp/mc0`, `mc1` (tarjetas); su lanzador ya hace copias | README + disco |
| FIFA Street / ReStreet (`fifa-street-pc-port`) | dentro de `~/.local/share/restreet/prefix` (Wine); aún sin partida creada | ? (sin jugar) |
| GoW PSP recompilado (`gow-psp-recomp`) | `<dir>/GoW_PSP_data/build/ms0` (memoria de PSP; el README dice que todo va en `GoW_PSP_data`) | README + disco |
| GoW 2 HD (`…gow2hd-windows`) | `%LOCALAPPDATA%\GoW2-Windows` = `<prefijo>/drive_c/users/steamuser/AppData/Local/GoW2-Windows`, con el prefijo **junto** a `<dir>` (`../proton-prefix`) | README (aún sin jugar) |
| Downhill Revived (`downhill-revived`) | `~/.local/share/downhill-revived/saves/card1` | disco |
| Ghost of Sparta PC (`…ghost-of-sparta-pc`) | ? (`~/.local/share/spartanport` solo tiene compilados y `gow3.ini`) | ? |
| CTR Nitro-Fueled PC (`octr-nitrofueled-pc`) | `~/.local/share/CTR-NitroFueled-PC` | disco: **sin partidas; lleva claves** (ver abajo) |
| GoW PC port (`gow-pc-port`) | ? | ? |
| Pokémon Recompiled (`…pokerecomp`) | ? (el README no lo dice; `emerald.pkmn` es el contenido del juego) | ? |

## Cuidados (importan para copiar y subir a la nube)
- **Nunca copiar claves ni identidades:** `~/.local/share/CTR-NitroFueled-PC/ryunet_online*.key` y `ryunet_online_keys.txt`, `~/.local/share/ReStreet/player-key.json`. Son secretos de cuenta en línea; una regla de partidas debe nombrar solo carpetas de partidas, no el directorio entero.
- **Excluir lo pesado y regenerable:** cachés de shaders (`cache/`, `dawn_cache.db`), registros (`logs/`, `*.log`), imágenes de contenido (`Partition*.img`), compilados (`out/`, `build/`), discos y ROM (`*.z64`, `.o2r`, `*.iso`).
- Una **tarjeta de memoria** es un solo archivo (`Mcd001.ps2`, `card1.mcd`, `*.MCD`): copiar completo, no por trozos. Los `*.pst` (estados) pesan 1,7 MB cada uno.
- La carpeta `preserve` del actualizador no siempre coincide con las partidas (LCS conserva `lcs/game/` entero; Silent Hill, ALBS y otros tienen `preserve = []`, así que **una actualización podría pisarlas**).

## Qué sigue (propuesta)
1. Una **tabla de reglas conocidas** en Forgeinator (`hub/partidas_conocidas.json`), por id o repositorio, con rutas con marcadores `<dir>`, `~` y `<prefijo>`, y lista de exclusiones. La ficha compartida las declara para los 27 juegos con ruta conocida.
2. Ampliar el contrato (ficha `saves`) con esos marcadores, sin rutas absolutas ni tu usuario.
3. Los 3 sin saber: jugar cinco minutos y crear una partida, y mirar qué carpeta cambia (se puede hacer con una foto del disco antes y después).
