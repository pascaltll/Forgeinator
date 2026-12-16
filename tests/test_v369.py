"""v3.69 · Dentro de un juego: recomendado, tu consola, sin comprobar, y otros aparatos y mods."""
from hub import agrupar, explorar, github


def e(i, name=None, tags=()):
    return {"id": i, "name": name or f"Zelda ({i})", "platform": "Nintendo 64", "repo": f"u/{i}", "tags": list(tags), "notes": "", "folder": i}


def no(_):
    return {"installed": False}


def split(cards, got, info=None, state=no):
    return {k: [x["id"] for x in v] for k, v in agrupar.sections(cards, info or {}, state, lambda x: got.get(x["id"]))}


def test_los_cuatro_apartados():
    cards = [e("win"), e("lin"), e("lin2"), e("nose"), e("nada"), e("droid", "Zelda (Android)"), e("rando", "Zelda (Randomizer)")]
    got = {"win": "windows", "lin": "linux", "lin2": "linux", "nada": "none", "droid": "windows", "rando": "linux"}
    s = split(cards, got, {"u/lin2": {"stars": 50}, "u/win": {"stars": 900}})
    assert s == {"recomendado": ["lin2"], "consola": ["lin", "win"], "sin": ["nose"], "otros": ["rando", "droid", "nada"]}


def test_el_instalado_manda_y_sin_nada_comprobado_no_se_recomienda():
    cards = [e("a"), e("b", "Zelda (Android)")]
    assert split(cards, {}) == {"sin": ["a"], "otros": ["b"]}
    assert split(cards, {}, state=lambda x: {"installed": x["id"] == "b"}) == {"recomendado": ["b"], "sin": ["a"]}


def test_un_nombre_de_aparato_con_descarga_linux_o_pc_se_queda():
    s = split([e("a", "UFC (PS4 PORT LINUX WINDOWS)"), e("b", "Zelda (Switch)")], {"a": "windows", "b": "linux"})
    assert s == {"recomendado": ["b"], "consola": ["a"]}


def test_que_descarga_trae(monkeypatch):
    rel = lambda *n: {"releases": [{"tag_name": "v1", "assets": [{"name": x, "size": 1, "browser_download_url": "u"} for x in n]}], "stale": False, "error": None}
    cases = {"u/l": rel("juego-linux-x86_64.AppImage"), "u/w": rel("juego-win64.zip"), "u/n": rel("juego.apk"),
             "u/v": {"releases": [], "stale": False, "error": None}, "u/x": {"releases": [], "stale": False, "error": "sin conexión"},
             "u/404": {"releases": [], "stale": False, "error": "repositorio o releases no encontrados"}}
    monkeypatch.setattr(github, "releases", lambda repo, **k: cases[repo])
    monkeypatch.setattr(github, "from_cache", lambda *a, **k: None)
    got = {r: agrupar.download({"repo": r}, fetch=True) for r in cases}
    assert got == {"u/l": "linux", "u/w": "windows", "u/n": "none", "u/v": "none", "u/x": None, "u/404": "none"}
    assert agrupar.download({"repo": "u/l"}) is None                          # sin permiso para consultar y sin nada guardado


def test_comprueba_como_mucho_doce(monkeypatch):
    asked = []
    monkeypatch.setattr(agrupar, "download", lambda x, fetch=False: asked.append(x["id"]) if fetch else None)
    agrupar.check([e(str(n)) for n in range(30)])
    assert len(asked) == agrupar.MAX_CHECK == 12


def test_orden_ports_de_forge(monkeypatch):
    monkeypatch.setattr(agrupar, "check", lambda m, **k: {x["id"]: {"a": "linux"}.get(x["id"]) for x in m})
    r = explorar.ports([e("a"), e("b"), e("c", "Otro")], no, "b", {})
    assert r["name"] == "Zelda" and [(s["key"], [p["id"] for p in s["items"]]) for s in r["sections"]] == [("recomendado", ["a"]), ("sin", ["b"])]
    assert r["sections"][0]["items"][0]["about"] == "Linux"
    assert explorar.ports([e("a")], no, "zz", {})["ok"] is False


def test_el_nombre_del_port_es_el_ultimo_parentesis():
    assert agrupar.port_name("Zelda (Switch 2) (NX2navi)", "u/r") == "NX2navi"
    assert agrupar.port_name("Zelda (Switch 2) (PS5_Longshot (Longshot for PS5))", "u/r") == "PS5_Longshot (Longshot for PS5)"
    assert agrupar.port_name("Zelda ( OnionOS Port)", "u/r") == "OnionOS Port"
