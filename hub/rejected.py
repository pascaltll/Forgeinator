"""v3.55 · La copia que el propio juego rechaza: se lee en su registro y queda marcada, con el motivo."""
import re
import time
from pathlib import Path

from . import estado, launchlog

PREFIX = "el juego la rechazó"
_SAYS = re.compile(r"this is not the retail|unsupported (rom|disc|iso|game version)|not a (valid|supported) (rom|disc|iso)"
                   r"|(wrong|incorrect) (region|rom|disc|version of the game)|(rom|iso|disc)\b.{0,30}(hash|checksum) (mismatch|does ?n.t match)", re.I)
_seen: dict = {}


def find(text: str, name: str) -> str:
    """La línea con la que el juego rechaza `name`; "" si no. Exige que el archivo se nombre poco antes."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if _SAYS.search(line) and any(name in x for x in lines[max(0, i - 40):i + 1]):
            return line.strip()[:120]
    return ""


def _logs(lid: str, install_dir):
    d = Path(install_dir)
    out = [d / "log.txt", d / "userdata" / "log.txt"]
    try:
        out += sorted(launchlog.dir_().glob(f"{lid}-*.out"), reverse=True)[:1]
    except OSError:
        pass
    return out


def scan(eid: str, lid: str, copy, install_dir) -> None:
    accepted = (estado.get(eid).get("file") or {}).get("t", 0)
    for log in _logs(lid, install_dir):
        try:
            if log.stat().st_mtime <= accepted:              # anterior a que la eligieras otra vez
                continue
            text = log.read_bytes()[:400_000].decode("utf-8", "replace")
        except OSError:
            continue
        said = find(text, Path(copy).name)
        if said:
            estado.note_file(eid, copy, False, f"{PREFIX}: {said}")
            return


def why(eid: str, lid: str = "", copy="", install_dir="") -> str:
    """El motivo por el que el juego rechazó esta copia, o "". Mira los registros como mucho cada 5 s."""
    if not copy:
        return ""
    if install_dir and time.time() - _seen.get((eid, str(copy)), 0.0) > 5:
        _seen[(eid, str(copy))] = time.time()
        scan(eid, lid, copy, install_dir)
    how = ((estado.get(eid).get("rejected") or {}).get(str(copy)) or {}).get("how", "")
    return how if how.startswith(PREFIX) else ""
