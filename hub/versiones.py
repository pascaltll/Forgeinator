"""v3.61 · Versiones de un juego en JSON, sin interfaz ni red, para la página de QAM Rail: `python3 -m hub.versiones <id>`."""
import json
import sys

from . import config, github, install


def rows(summary: list, installed: str, limit: int = 15) -> list:
    """Puro (probado): las releases recientes, marcando la instalada y las que son más nuevas que ella."""
    tags = [r["tag"] for r in summary]
    at = tags.index(installed) if installed in tags else None
    return [{"tag": r["tag"], "date": str(r.get("published") or "")[:10], "prerelease": bool(r.get("prerelease")),
             "linux": r.get("linux", 0), "windows": r.get("windows", 0),
             "installed": r["tag"] == installed, "newer": at is not None and i < at} for i, r in enumerate(summary[:limit])]


def cached_name(repo: str) -> str:
    """La caché guarda el repo con sus mayúsculas y el lanzador lo da en minúsculas."""
    want = repo.replace("/", "__").lower() + ".json"
    hit = next((f.stem for f in (config.CACHE / "gh").glob("*.json") if f.name.lower() == want), "")
    return hit.replace("__", "/", 1) or repo


def versions(lid: str) -> dict:
    g = next((g for g in install.launcher_games() if g["id"] == lid), None)
    if not g:
        return {"ok": False, "error": "no conozco ese juego"}
    try:
        installed = (g["dir"] / g["version_file"]).read_text(encoding="utf-8").strip()[:40]
    except (OSError, UnicodeDecodeError):
        installed = ""
    hit = github.from_cache(cached_name(g["repo"]), config.DEFAULT_SETTINGS["arch"]) if g["repo"] else None
    return {"ok": True, "installed": installed, "checked": int(hit[2]) if hit else 0, "releases": rows(hit[1], installed) if hit else []}


if __name__ == "__main__":
    print(json.dumps(versions(sys.argv[1] if len(sys.argv) > 1 else ""), ensure_ascii=False))
