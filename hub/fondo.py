"""v3.49 · Repaso en segundo plano: comprueba los archivos enlazados antes de estado.json y rellena el arte que falta.
Nunca sustituye nada que ya exista; un archivo que antes se aceptó y no coincide sigue como «aceptado»."""
import re
import sys
import time
from pathlib import Path

from . import estado, formats, gamedict, library, sgdb, steamart

ART_KINDS = ("portrait", "banner", "hero", "logo")
ART_RETRY = 7 * 86400


def _log(msg):
    print(f"[repaso] {msg}", file=sys.stderr, flush=True)


def verify_links(entries, pause=lambda: None) -> int:
    """Devuelve cuántos archivos quedaron verificados por hash o serial."""
    n = 0
    for e in entries:
        link = library.link_get(e["id"])
        if not link or not Path(link).is_file():
            continue
        rec = estado.get(e["id"]).get("file") or {}
        if rec.get("path") == str(link) and rec.get("sig") == estado._sig(link):
            continue
        req = e.get("requires") or {}
        pause()
        try:
            if formats.kind(link) == "plain" and any(req.get(k) for k in ("sha1", "crc32", "md5", "serials")):
                r = library.match(link, req)
                estado.note_file(e["id"], link, True, r["how"] if r["ok"] else "no coincide con los datos del catálogo")
                n += bool(r["ok"])
                _log(f"{e['id']}: {'verificado (' + r['how'] + ')' if r['ok'] else 'no coincide; queda como aceptado'}")
            else:
                estado.note_file(e["id"], link, True, "sin hash conocido")
        except OSError as ex:
            _log(f"{e['id']}: no pude leerlo: {ex}")
    return n


def _norm(s) -> str:
    s = re.sub(r"\s*[\(\[][^)\]]*[\)\]]", "", str(s))
    return re.sub(r"[^a-z0-9]", "", s.lower().replace("&", "and"))


def pick(results, title):
    """El resultado que es exactamente ese juego, o None (mejor sin carátula que con la de otro)."""
    want = _norm(title)
    return next((r for r in results if want and _norm(r.get("name", "")) == want), None)


def missing_art(art_dir: Path, grids, appid) -> list:
    return [k for k in ART_KINDS if not steamart._hub_file(art_dir, k) and not steamart.steam_file(grids, appid, k)]


def fill_art(eid, title, art_dir: Path, kinds, api=sgdb, convert=None) -> list:
    """Baja de SteamGridDB lo que falta. Devuelve las clases que quedaron puestas."""
    rec = estado.get(eid).get("art_tried") or 0
    if not kinds or time.time() - rec < ART_RETRY or not api.key():
        return []
    done = []
    try:
        game = pick(api.search(title), title)
        if not game:
            _log(f"{eid}: sin resultado exacto para «{title}»; no pongo arte")
        for k in kinds if game else []:
            imgs = api.images(k, game["id"], limit=1)
            if not imgs:
                continue
            art_dir.mkdir(parents=True, exist_ok=True)
            tmp = art_dir / f"_{k}.dl"
            api.fetch(imgs[0]["url"], tmp)
            (convert or _to_png)(tmp, art_dir / f"{k}.png")
            tmp.unlink(missing_ok=True)
            done.append(k)
    except Exception as ex:  # noqa: BLE001 — sin red o sin clave válida: se reintenta otro día
        _log(f"{eid}: arte: {type(ex).__name__}: {ex}")
        return done
    estado._update(eid, lambda r: r.__setitem__("art_tried", int(time.time())))
    if done:
        _log(f"{eid}: arte descargado: {', '.join(done)}")
    return done


def _to_png(src: Path, dst: Path):
    import pygame
    pygame.image.save(pygame.image.load(str(src)), str(dst))
