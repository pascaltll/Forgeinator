"""v3.49 · Repaso en segundo plano: comprueba los archivos enlazados antes de estado.json y rellena el arte que falta.
Nunca sustituye nada que ya exista; un archivo que antes se aceptó y no coincide sigue como «aceptado»."""
import os
import re
import sys
import time
import zlib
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


def clean_title(title: str) -> str:
    """El nombre del juego sin lo que describe al port: «ToyStory2» → «Toy Story 2», «… HD for Windows» fuera."""
    t = re.sub(r"(?i)\s+(?:hd\s+)?(?:for\s+(?:windows|linux|pc)|recompiled)\b.*$", "", str(title)).strip()
    if " " not in t:
        t = re.sub(r"(?<=[a-z])(?=[A-Z0-9])", " ", t)
    return t or str(title)


def titles(e, fallback) -> list:
    """Nombres con los que buscar el arte, del más fiable al menos: el que se eligió a mano, el del diccionario y, al final, el del proyecto."""
    it = gamedict.info(e) or {}
    out = [estado.get(e["id"]).get("art_name"), it.get("art"), it.get("game"), e.get("group"), fallback]
    seen, res = set(), []
    for t in out:
        t = clean_title(t) if t else ""
        if t and _norm(t) not in seen:
            seen.add(_norm(t))
            res.append(t)
    return res


def remember(eid, name):
    """Lo elegido en la búsqueda manual vale para los siguientes repasos."""
    estado._update(eid, lambda r: (r.__setitem__("art_name", str(name)), r.pop("art_tried", None)))


def pick(results, title, year=0):
    """El resultado que es exactamente ese juego, o None (mejor sin carátula que con la de otro). Con varios del mismo nombre, el más
    antiguo: un port es de un juego viejo (Most Wanted de 2005, no el de 2012)."""
    want = _norm(title)
    same = [r for r in results if want and _norm(r.get("name", "")) == want]
    if year:
        same = [r for r in same if time.gmtime(r.get("date") or 0).tm_year == year] or same
    return min(same, key=lambda r: r.get("date") or float("inf")) if same else None


def image_ext(data: bytes) -> str:
    """'.png' / '.jpg' / '.webp' si la imagen está entera; '' si llegó cortada o no es una imagen."""
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        i = 8
        while i + 12 <= len(data):
            n = int.from_bytes(data[i:i + 4], "big")
            if i + 12 + n > len(data) or zlib.crc32(data[i + 4:i + 8 + n]) != int.from_bytes(data[i + 8 + n:i + 12 + n], "big"):
                return ""
            if data[i + 4:i + 8] == b"IEND":
                return ".png"
            i += 12 + n
        return ""
    if data[:3] == b"\xff\xd8\xff":
        return ".jpg" if data.rstrip(b"\0")[-2:] == b"\xff\xd9" else ""
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp" if len(data) >= int.from_bytes(data[4:8], "little") + 8 else ""
    return ""


def missing_art(art_dir: Path, grids, appid) -> list:
    return [k for k in ART_KINDS if not steamart._hub_file(art_dir, k) and not steamart.steam_file(grids, appid, k)]


def fill_art(eid, title, art_dir: Path, kinds, api=sgdb, year=0) -> list:
    """`title`: un nombre o varios (se prueban en orden)."""
    # Baja de SteamGridDB lo que falta y devuelve las clases que quedaron puestas.
    names = [title] if isinstance(title, str) else list(title)
    rec = estado.get(eid).get("art_tried") or 0
    asked = "|".join(names)
    if not kinds or (time.time() - rec < ART_RETRY and estado.get(eid).get("art_asked") == asked) or not api.key():
        return []
    done, game = [], None
    try:
        for t in names:
            t = clean_title(t)
            game = pick(api.search(t), t, year)
            if game:
                break
        if not game:
            _log(f"{eid}: sin resultado exacto para {names}; no pongo arte")
        for k in kinds if game else []:
            imgs = api.images(k, game["id"], limit=1)
            if not imgs:
                continue
            art_dir.mkdir(parents=True, exist_ok=True)
            tmp = art_dir / f"_{k}.{os.getpid()}.dl"      # dos repasos a la vez no se pisan
            api.fetch(imgs[0]["url"], tmp)
            data = tmp.read_bytes()
            ext = image_ext(data)
            if ext:
                tmp.replace(art_dir / (k + ext))
            else:
                tmp.unlink(missing_ok=True)
                _log(f"{eid}: {k}: la imagen llegó dañada; no la guardo")
                continue
            done.append(k)
    except Exception as ex:  # noqa: BLE001 — sin red o sin clave válida: se reintenta otro día
        _log(f"{eid}: arte: {type(ex).__name__}: {ex}")
        return done
    estado._update(eid, lambda r: r.update(art_tried=int(time.time()), art_asked=asked))
    if done:
        _log(f"{eid}: arte descargado: {', '.join(done)}")
    return done

