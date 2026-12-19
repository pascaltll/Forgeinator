"""v3.75 · Copia de las partidas ANTES de actualizar, reinstalar o cambiar de versión un juego, y rutas que la actualización no pisa.

Qué son «las partidas» de un juego lo dice `hub.juegos.saves_of` (tabla `partidas_conocidas.json` + `preserve` + modo portátil), con
los marcadores `<dir>` (carpeta del juego), `<prefix>` (prefijo de Proton) y `~`. Nunca se copia nada de `exclude` (claves, cachés,
registros…). Las copias van a «<datos de Forgeinator>/partidas-previas/<juego>/<fecha>/» (las 5 últimas). Es independiente de GameFix:
si GameFix está, sus copias y su nube se suman; si no, esta copia ya basta.  `python3 -m hub.partidas list|snap|restore <juego> …`"""
import glob
import hashlib
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

from . import config, juegos

KEEP = 5
MAX_TOTAL = 512 * 1024 * 1024
_SUB = {"<dir>": "dir", "<prefix>": "prefix", "~": "home"}


def store(lid: str = "") -> Path:
    return config.DATA / "partidas-previas" / lid if lid else config.DATA / "partidas-previas"


def card(lid: str, dest) -> dict:
    """El campo `saves` de este juego (el mismo que publica la ficha) o None."""
    from . import install
    g = next((x for x in install.launcher_games() if x["id"] == lid), None) or {}
    return juegos.saves_of(g.get("preserve") or [], bool(g.get("portable")), juegos.known_paths(lid), juegos.prefix_marker(dest),
                           juegos.known_exclude(lid))


def _lista(v) -> list:
    return list(v) if isinstance(v, (list, tuple)) else []


def _prefix(c: dict, dest) -> str:
    mp = c.get("prefix")
    if isinstance(mp, str) and re.match(r"^<dir>(/\.\.)?/proton-prefix$", mp):
        return os.path.normpath(mp.replace("<dir>", str(dest)))
    return ""


_GLOB = re.compile(r"[*?\[]")


def too_broad(rest: str, depth: int) -> bool:
    """Puro (probado): ¿la parte de la ruta tras el marcador es tan amplia que copiaría media carpeta? Hace falta empezar por
    `depth` trozos literales (sin comodines ni «.»): `<dir>/saves` vale, `<dir>/*`, `<dir>/.` o `~/.config` no."""
    parts = [x for x in rest.split("/") if x]
    lit = 0
    for x in parts:
        if x == "." or _GLOB.search(x):
            break
        lit += 1
    return lit < depth


def _real(pat: str, dest, pfx: str, home: str):
    """Patrón con marcador → ruta real (con comodines solo del patrón; la carpeta base va «escapada»: `Juego [USA]` es un nombre,
    no un conjunto de letras), o None si no vale (sin marcador, con «..», demasiado amplia o sin prefijo)."""
    if not isinstance(pat, str) or ".." in pat.split("/"):
        return None
    if pat.startswith("<dir>/") and not too_broad(pat[6:], 1):
        return glob.escape(str(dest)) + pat[5:]
    if pat.startswith("~/") and not too_broad(pat[2:], 3 if pat[2:].startswith(".local/") else 2):   # ~/.local/share/<juego>/…
        return glob.escape(home) + pat[1:]
    if pat.startswith("<prefix>/") and pfx and not too_broad(pat[9:], 1):
        return glob.escape(pfx) + pat[8:]
    return None


def _marker(p: str, dest, pfx: str, home: str):
    for root, mark in ((str(dest), "<dir>"), (pfx, "<prefix>"), (home, "~")):
        if root and p.startswith(root.rstrip("/") + "/"):
            return mark + p[len(root.rstrip("/")):]
    return None


def expand(c: dict, dest) -> list:
    """[(ruta real, marcador)] de los archivos de partidas que existen ahora. Sin enlaces simbólicos ni nada excluido."""
    pfx, home, out, seen = _prefix(c, dest), os.path.expanduser("~"), [], set()
    for pat in _lista(c.get("paths")):
        real = _real(pat, dest, pfx, home)
        if not real:
            continue
        for hit in sorted(glob.glob(real)):
            if os.path.islink(hit):
                continue
            isdir = os.path.isdir(hit)
            items = [os.path.join(dp, f) for dp, _d, fs in os.walk(hit) for f in fs] if isdir else [hit]
            for p in items:
                if os.path.islink(p) or not os.path.isfile(p) or p in seen:
                    continue
                rel = os.path.basename(hit) + "/" + os.path.relpath(p, hit) if isdir else os.path.basename(p)
                if juegos.is_excluded(rel, c.get("exclude") or []):
                    continue
                m = _marker(p, dest, pfx, home)
                if m:
                    seen.add(p)
                    out.append((p, m))
    return sorted(out, key=lambda x: x[1])


def _digest(files) -> str:
    h = hashlib.sha256()
    for p, m in files:
        h.update(m.encode())
        with open(p, "rb") as fh:
            for b in iter(lambda: fh.read(1 << 16), b""):
                h.update(b)
    return h.hexdigest()


def _sub(marker: str) -> str:
    for k, v in _SUB.items():
        if marker.startswith(k + "/"):
            return v + marker[len(k):]
    return ""


def list_snapshots(lid: str) -> list:
    out = []
    d = store(lid)
    for s in sorted((x for x in d.iterdir() if x.is_dir()), key=lambda x: x.name, reverse=True) if d.is_dir() else []:
        try:
            m = json.loads((s / "meta.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(m, dict):                      # copia dañada o ajena: se ignora
            continue
        m["id"] = s.name
        out.append(m)
    return out


def snapshot(lid: str, dest, reason: str = "manual", stamp: str = None) -> dict:
    """Copia las partidas del juego. Nunca lanza: devuelve {ok, files, bytes, id} o {ok: False, msg}."""
    try:
        dest = Path(dest)
        c = card(lid, dest)
        if not c:
            return {"ok": False, "empty": True, "msg": "No sé dónde guarda este juego sus partidas"}
        files = expand(c, dest)
        if not files:
            return {"ok": False, "empty": True, "msg": "No hay partidas guardadas"}
        total = sum(os.path.getsize(p) for p, _ in files)
        if total > MAX_TOTAL:
            return {"ok": False, "msg": "Las partidas ocupan %d MB: demasiado para copiarlas" % (total // 1048576)}
        dig = _digest(files)
        prev = list_snapshots(lid)
        if prev and prev[0].get("digest") == dig:
            return {"ok": True, "same": True, "id": prev[0]["id"], "files": len(files), "bytes": total, "msg": "Sin cambios desde la última copia"}
        sid = stamp or time.strftime("%Y%m%d-%H%M%S")
        base = sid
        n = 1
        while (store(lid) / sid).exists():
            n += 1
            sid = f"{base}-{n}"
        d = store(lid) / sid
        for p, m in files:
            t = d / "f" / _sub(m)
            t.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, t)
        meta = {"at": int(time.time()), "reason": reason, "digest": dig, "prefix": c.get("prefix") or "",
                "files": [{"m": m, "size": os.path.getsize(p)} for p, m in files]}
        tmp = d / "meta.json.tmp"
        tmp.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, d / "meta.json")
        for old in list_snapshots(lid)[KEEP:]:
            shutil.rmtree(store(lid) / old["id"], ignore_errors=True)
        return {"ok": True, "id": sid, "files": len(files), "bytes": total}
    except Exception as e:  # noqa: BLE001 — una copia que falla no debe impedir actualizar, pero queda dicho
        print(f"[partidas] no pude copiar las partidas de {lid}: {type(e).__name__}: {e}", file=sys.stderr, flush=True)
        return {"ok": False, "msg": f"{type(e).__name__}: {e}"}


def restore(lid: str, dest, sid: str) -> dict:
    """Devuelve a su sitio los archivos de una copia (antes guarda lo de ahora como otra copia). Solo escribe en rutas válidas."""
    dest = Path(dest)
    meta = next((m for m in list_snapshots(lid) if m["id"] == sid), None)
    if not meta:
        return {"ok": False, "msg": "No encuentro esa copia"}
    snapshot(lid, dest, "antes-de-restaurar")
    c = {"prefix": meta.get("prefix") if isinstance(meta.get("prefix"), str) else ""}
    pfx, home, n = _prefix(c, dest), os.path.expanduser("~"), 0
    for f in meta.get("files") if isinstance(meta.get("files"), list) else []:
        m = f.get("m", "") if isinstance(f, dict) else ""
        if not isinstance(m, str) or not m:
            continue
        real = _real(m, dest, pfx, home)
        src = store(lid) / sid / "f" / _sub(m) if _sub(m) else None
        if not real or not src or ".." in _sub(m).split("/") or not src.is_file() or os.path.islink(real) or any(ch in real for ch in "*?["):
            continue
        Path(real).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, real)
        n += 1
    return {"ok": True, "restored": n}


def protect(lid: str, dest) -> list:
    """Rutas (relativas a la carpeta del juego) que una actualización no debe pisar: las partidas declaradas dentro de <dir>."""
    dest = Path(dest)
    c = card(lid, dest)
    rels = set()
    for pat in _lista((c or {}).get("paths")):
        if not pat.startswith("<dir>/"):
            continue
        real = _real(pat, dest, "", "")
        for hit in glob.glob(real or ""):
            if not os.path.islink(hit):
                rels.add(os.path.relpath(hit, dest))
    rels = {r for r in rels if r not in (".", "") and not r.startswith("..")}      # nunca «todo» ni algo fuera de la carpeta
    return sorted(r for r in rels if not any(r != o and r.startswith(o + "/") for o in rels))


def put_back(lid: str, dest, old) -> int:
    """Tras instalar una versión limpia: las partidas de la carpeta apartada (`old`) vuelven encima de lo nuevo."""
    dest, old, n = Path(dest), Path(old), 0
    for rel in protect(lid, old):
        src = old / rel
        files = [src] if src.is_file() else [Path(dp) / f for dp, _d, fs in os.walk(src) for f in fs]
        for f in files:
            if f.is_symlink() or juegos.is_excluded(os.path.relpath(f, old)):
                continue
            t = dest / os.path.relpath(f, old)
            t.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, t)
            n += 1
    return n


if __name__ == "__main__":
    from . import install
    a = sys.argv[1:]
    if len(a) >= 2 and a[0] in ("list", "snap", "restore"):
        g = next((x for x in install.launcher_games() if x["id"] == a[1]), None)
        if not g:
            sys.exit(f"No hay un juego «{a[1]}» en el launcher")
        if a[0] == "list":
            for s in list_snapshots(a[1]):
                print(s["id"], s["reason"], len(s["files"]), "archivo(s)")
        elif a[0] == "snap":
            print(snapshot(a[1], g["dir"], "manual"))
        elif len(a) >= 3:
            print(restore(a[1], g["dir"], a[2]))
    else:
        print("uso: python3 -m hub.partidas list|snap <juego>  ·  restore <juego> <copia>")
