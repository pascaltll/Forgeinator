"""v3.36 · Carátulas sincronizadas entre Steam y Forgeinator, en los dos sentidos.

Steam guarda el arte de cada acceso no-Steam como archivos en `userdata/<usuario>/config/grid/` (lo escriben la edición de
Steam, el plugin SteamGridDB y QAM Rail). Forgeinator guarda el suyo en `<juego>/art/<clave>.<ext>`.

En cada pasada, por juego y por clave (portrait, banner, hero, logo, icon):
- iguales (mismo contenido): solo se anota;
- cambió en Steam (o solo existe allí): se copia a Forgeinator; el archivo anterior se aparta a `art/.steam-anterior/`, nunca se borra;
- cambió en Forgeinator (o solo existe aquí): el juego se marca para enviarlo a Steam (lo hace la interfaz por QAM Rail);
- cambiaron los dos: gana el más reciente.
«Cambió» = distinto de lo anotado en la pasada anterior (`steam-art-sync.json`): sin ese registro, gana el más reciente.
"""
import hashlib
import json
import os
import shutil
import time
from pathlib import Path

from . import steamlib

# clave de Forgeinator → nombre del archivo en grid/ (sin extensión) para el appid de 32 bits
GRID = {"portrait": "{a}p", "banner": "{a}", "hero": "{a}_hero", "logo": "{a}_logo", "icon": "{a}_icon"}
EXTS = (".png", ".jpg", ".jpeg", ".webp")
BACKUP_DIR = ".steam-anterior"


def grid_dirs() -> list:
    out = []
    for f in steamlib.shortcut_files():
        d = f.parent / "grid"
        if d.is_dir():
            out.append(d)
    return out


def _fp(p: Path):
    st = p.stat()
    return [st.st_mtime_ns, st.st_size]


def _digest(p: Path) -> str:
    h = hashlib.sha1()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def steam_file(grids, appid: int, key: str):
    """El archivo de Steam más reciente para esa clave (en cualquier usuario), o None."""
    stem = GRID[key].format(a=int(appid) & 0xFFFFFFFF)
    best = None
    for g in grids:
        for ext in EXTS:
            p = g / f"{stem}{ext}"
            try:
                if p.is_file() and (best is None or p.stat().st_mtime_ns > best.stat().st_mtime_ns):
                    best = p
            except OSError:
                continue
    return best


def _hub_file(art_dir: Path, key: str):
    for ext in EXTS:
        p = art_dir / f"{key}{ext}"
        if p.is_file():
            return p
    return None


def _pull(src: Path, art_dir: Path, key: str) -> Path:
    """Copia la de Steam a Forgeinator; las que hubiera de esa clave se apartan a `art/.steam-anterior/` (no se borran)."""
    art_dir.mkdir(parents=True, exist_ok=True)
    bak = art_dir / BACKUP_DIR
    stamp = time.strftime("%Y%m%d-%H%M%S")
    for ext in EXTS:
        old = art_dir / f"{key}{ext}"
        if old.is_file():
            bak.mkdir(exist_ok=True)
            os.replace(old, bak / f"{key}-{stamp}{ext}")
    ext = src.suffix.lower() if src.suffix.lower() in EXTS else ".png"
    dst = art_dir / f"{key}{ext}"
    tmp = dst.with_name(dst.name + ".tmp")
    shutil.copy2(src, tmp)
    os.replace(tmp, dst)
    return dst


def load_state(path: Path) -> dict:
    try:
        d = json.loads(Path(path).read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def save_state(path: Path, state: dict) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(state, indent=1, sort_keys=True), encoding="utf-8")
    os.replace(tmp, path)


def sync(games, state_path: Path, grids=None) -> dict:
    """games: [(lid, appid, art_dir)]. Copia de Steam lo que cambió allí y devuelve qué juegos hay que enviar a Steam.
    Devuelve {"pulled": [(lid, clave)], "push": [lid], "errors": [texto]}."""
    grids = grid_dirs() if grids is None else grids
    state = load_state(state_path)
    pulled, push, errors = [], [], []
    for lid, appid, art_dir in games:
        if not appid:
            continue
        art_dir = Path(art_dir)
        rec_all = state.setdefault(lid, {})
        for key in GRID:
            try:
                s, h = steam_file(grids, appid, key), _hub_file(art_dir, key)
                if s is None and h is None:
                    rec_all.pop(key, None)
                    continue
                rec = rec_all.get(key) or {}
                s_fp, h_fp = (_fp(s) if s else None), (_fp(h) if h else None)
                if s_fp == rec.get("s") and h_fp == rec.get("h"):
                    continue                                        # nada cambió desde la última pasada
                if s and h and _digest(s) == _digest(h):
                    rec_all[key] = {"s": s_fp, "h": h_fp}
                    continue
                s_new = s is not None and s_fp != rec.get("s")
                h_new = h is not None and h_fp != rec.get("h")
                if h is not None and rec.get("hp") == h_fp:             # esta ya se envió a Steam
                    if s_new:
                        rec_all[key] = {"s": s_fp, "h": h_fp}         # lo que cambió en Steam es nuestro envío (eco): no se copia de vuelta
                    continue                                        # o Steam aún no la tiene: no se reenvía hasta que cambie aquí

                take_steam = s_new and (h is None or not h_new or s_fp[0] >= h_fp[0])
                if take_steam:
                    dst = _pull(s, art_dir, key)
                    rec_all[key] = {"s": s_fp, "h": _fp(dst)}
                    pulled.append((lid, key))
                elif h is not None and (h_new or s is None):
                    if lid not in push:
                        push.append(lid)                            # se anota cuando Steam ya tenga la misma (rama «iguales»)
                else:
                    rec_all[key] = {"s": s_fp, "h": h_fp}
            except OSError as ex:
                errors.append(f"{lid}/{key}: {ex}")
        if not rec_all:
            state.pop(lid, None)
    save_state(state_path, state)
    return {"pulled": pulled, "push": push, "errors": errors}


def mark_pushed(state_path: Path, games) -> None:
    """Tras enviarlas a Steam: anota qué versión de Forgeinator se envió (games: [(lid, art_dir)])."""
    state = load_state(state_path)
    for lid, art_dir in games:
        rec_all = state.setdefault(lid, {})
        for key in GRID:
            h = _hub_file(Path(art_dir), key)
            if h is not None:
                rec = rec_all.setdefault(key, {})
                rec["hp"] = _fp(h)
    save_state(state_path, state)
