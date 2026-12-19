"""v3.59 · Ficha compartida de los juegos instalados, para que el selector de QAM Rail los enseñe con su nombre limpio.

Forgeinator es el único que escribe el archivo; QAM Rail solo lo lee (docs del diseño: qam-rail/docs/integracion-forgeinator.md).
Contrato v1: ~/.local/share/forgeinator/juegos.json = {"v":1,"games":[{key, steam_appid, title, variant, kind,
installed_version, available_version, state, saves?}], "channel"}. `saves` (v3.73, opcional) = {portable, paths:[rutas relativas
a la carpeta del juego donde están las partidas]}: para que GameFix las copie y sincronice (gamefix/docs/contrato-partidas.md). QAM Rail pide abrir un juego dejando abrir.json al lado
({"v":1,"key":…,"t":segundos}). Sin rutas de tus archivos ni nada privado. `python3 -m hub.juegos` lo publica a mano."""
import json
import os
import re
import sys
import time
from pathlib import Path

from . import install, qamlink, steamlib, config

_SAVE_LIKE = re.compile(r"(save|memcard|user_?data|profile)", re.I)
_NOT_SAVE = re.compile(r"(backup|\.bak|cache|shader|log)", re.I)
_PROJECT = re.compile(r"recomp|decomp|port|windows|linux|-pc\b", re.I)
_KINDS = (("decomp", "decomp"), ("recomp", "recomp"), ("windows", "windows"))


def target() -> Path:
    return Path(os.environ.get("HUB_JUEGOS") or "~/.local/share/forgeinator/juegos.json").expanduser()


def _kind(text: str) -> str:
    t = text.lower()
    return next((k for word, k in _KINDS if word in t), "")


def clean(name: str) -> tuple:
    """(título, variante, tipo) a partir del nombre largo: «Juego (ProyectoDecomp) — USA original»."""
    title, _, variant = name.strip().partition(" — ")
    kind = ""
    m = re.search(r"\s+\(([^()]*)\)$", title)
    if m and _PROJECT.search(m.group(1)):            # «(2005)» o «(PS1)» se quedan: son parte del nombre
        kind, title = _kind(m.group(1)), title[:m.start()]
    m = re.search(r"\s+(beta\s+[\d.]+)$", title, re.I)
    if m:
        variant, title = variant or m.group(1), title[:m.start()]
    m = re.search(r"\s+(Recompiled|Recomp|Decomp)$", title, re.I)
    if m:
        kind, title = kind or _kind(m.group(1)), title[:m.start()]
    return title.strip(), variant.strip(), kind


def saves_of(preserve: list, portable: bool):
    """Puro (probado). Dónde están las partidas de un juego, en rutas RELATIVAS a su carpeta (sin tu usuario): lo que el
    actualizador conserva (`preserve`) y que parece de partidas, más config/ y data/ en modo portátil. None si no se sabe."""
    out = []
    for item in preserve:
        p = str(item).strip().rstrip("/")
        if p and not p.startswith("/") and ".." not in p.split("/") and _SAVE_LIKE.search(p) and not _NOT_SAVE.search(p) and p not in out:
            out.append(p)
    if portable:
        out += [d for d in ("config", "data") if d not in out]
    return {"portable": bool(portable), "paths": out} if out else None


def cards(games: list) -> list:
    """Puro (probado). games: [{id, name, version, installed, repo, appid, steam_name}]. Solo instalados y con acceso de Steam;
    un acceso aparece una sola vez."""
    out, seen = [], set()
    for g in games:
        if not g.get("installed") or g.get("appid") is None:
            continue
        appid = int(g["appid"]) & 0xFFFFFFFF
        if appid in seen:
            continue
        seen.add(appid)
        title, variant, kind = clean(g.get("name") or g.get("steam_name") or g["id"])
        _, steam_variant, steam_kind = clean(g.get("steam_name") or "")
        variant = variant or steam_variant
        if variant.lower() in title.lower():          # «…: Turbocharged» no necesita decirlo dos veces
            variant = ""
        out.append({"key": f"forgeinator:{g['id']}", "steam_appid": appid, "title": title, "variant": variant,
                    "kind": kind or steam_kind or _kind(g.get("repo") or "") or "port",
                    "installed_version": g.get("version") or "",
                    "available_version": g["available"] if g.get("available") not in (None, "", g.get("version")) else "", "state": "ready"}
                   | ({"saves": g["saves"]} if g.get("saves") else {}))
    return out


def collect() -> list:
    """Lee el lanzador y los accesos de Steam de este equipo."""
    shortcuts, known = steamlib.shortcuts(), qamlink.known_appids(config.DATA)
    out = []
    for g in install.launcher_games():
        sc = steamlib.find(g["id"], g["name"], shortcuts)
        try:
            version = (g["dir"] / g["version_file"]).read_text(encoding="utf-8").strip()[:40]
        except (OSError, UnicodeDecodeError):
            version = ""
        out.append({"id": g["id"], "name": g["name"], "repo": g["repo"], "version": version, "installed": g["dir"].is_dir(),
                    "appid": sc["appid"] if sc and sc["appid"] is not None else known.get(g["id"]), "steam_name": sc["name"] if sc else "",
                    "saves": saves_of(g.get("preserve") or [], bool(g.get("portable")))})
    return out


def previous(path: Path = None) -> dict:
    """{key: (instalada, disponible)} de la ficha ya escrita."""
    try:
        games = json.loads((path or target()).read_text(encoding="utf-8"))["games"]
        return {g["key"]: (g.get("installed_version", ""), g.get("available_version", "")) for g in games}
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def keep(games: list, old: dict) -> list:
    """Sin comprobación nueva (p. ej. por terminal) se conserva el aviso mientras la versión instalada no cambie."""
    out = []
    for g in games:
        inst, avail = old.get(f"forgeinator:{g['id']}", ("", ""))
        out.append(dict(g, available=avail) if avail and inst == g.get("version") else g)
    return out


def take_request(now: float = None, path: Path = None):
    """Lee y retira la petición de QAM Rail: devuelve el id del juego, o None (no hay, está rota o tiene más de 2 minutos)."""
    path = path or target().with_name("abrir.json")
    try:
        raw = path.read_text(encoding="utf-8")
        path.unlink()
        d = json.loads(raw)
        key, t = str(d["key"]), float(d["t"])
        if d.get("v") != 1 or not key.startswith("forgeinator:") or abs((now or time.time()) - t) > 120:
            return None
        return key.split(":", 1)[1]
    except (OSError, ValueError, KeyError, TypeError):
        return None


def write(cards_: list, path: Path = None) -> bool:
    """Escribe de forma atómica; True si cambió."""
    path = path or target()
    text = json.dumps({"v": 1, "channel": "stable" if config.CHANNEL == "stable" else "dev", "games": cards_}, ensure_ascii=False, indent=1)
    try:
        if path.read_text(encoding="utf-8") == text:
            return False
    except OSError:
        pass
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)
    return True


def publish(updates: dict = None) -> int:
    """Publica la ficha; nunca interrumpe a Forgeinator. updates = {id: versión nueva} (None = no se sabe: se conserva).
    Devuelve cuántos juegos (-1 si falló)."""
    try:
        games = collect()
        games = keep(games, previous()) if updates is None else [dict(g, available=updates.get(g["id"], "")) for g in games]
        found = cards(games)
        write(found)
        return len(found)
    except Exception as ex:  # noqa: BLE001
        print(f"[juegos] no pude publicar la ficha: {type(ex).__name__}: {ex}", file=sys.stderr, flush=True)
        return -1


if __name__ == "__main__":
    n = publish()
    print(f"{n} juego(s) en {target()}")
