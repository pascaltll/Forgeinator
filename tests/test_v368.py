"""v3.68 · Un juego, varios proyectos: agrupar sin tocar ids ni carpetas; consola según la lista más fiable."""
import json

from hub import agrupar, catalog, explorar, indexers


def e(i, name, platform="Nintendo 64", repo=None, tags=()):
    return {"id": i, "name": name, "platform": platform, "repo": f"u/{i}" if repo is None else repo, "tags": list(tags), "notes": "", "folder": i}


def no(_):
    return {"installed": False}


def test_nombre_sin_el_port():
    assert agrupar.base_name("Majora's Mask (2 Ship 2 Harkinian)") == "Majora's Mask"
    assert agrupar.base_name("Prince of Persia (PC) (PoP for Android)") == "Prince of Persia"
    assert agrupar.base_name("DOA (doaxbv-re (DOAXVB Port))") == "DOA"
    assert agrupar.base_name("(nombre)") == "(nombre)" and agrupar.port_name("Ballance", "x/Ballanced") == "x/Ballanced"
    assert agrupar.port_name("Zelda (Ship of Harkinian)", "h/s") == "Ship of Harkinian"


def test_une_por_nombre_y_por_game_key():
    cards = [e("a", "Conker (Recompiled)"), e("b", "conker", "PC"), e("c", "Otro nombre"), e("d", "Banjo")]
    info = {"u/a": {"game_key": "conker"}, "u/c": {"game_key": "conker"}}
    g = agrupar.group(cards, info)
    assert [sorted(x["id"] for x in m) for m in g] == [["a", "b", "c"], ["d"]]


def test_no_une_consolas_distintas():
    cards = [e("a", "Sonic", "Nintendo 64"), e("b", "Sonic", "Mega Drive"), e("c", "Sonic", "PC")]
    assert [len(m) for m in agrupar.group(cards, {})] == [1, 1, 1]           # con dos consolas, el de «PC» no se adivina
    assert [len(m) for m in agrupar.group([cards[0], cards[2]], {})] == [2]


def test_el_primero_es_el_instalado_y_luego_estrellas():
    cards = [e("a", "Z"), e("b", "Z"), e("c", "Z")]
    info = {"u/a": {"stars": 5}, "u/b": {"stars": 90, "release": "1.0"}, "u/c": {"stars": 1}}
    assert [x["id"] for x in agrupar.order(cards, info, no)] == ["b", "a", "c"]
    assert agrupar.order(cards, info, lambda x: {"installed": x["id"] == "c"})[0]["id"] == "c"


def test_explorar_de_forge_da_una_entrada_por_juego():
    cards = [e("a", "Zelda (Uno)"), e("b", "Zelda (Dos)", tags=["linux"]), e("c", "Crash", "PlayStation")]
    info = {"u/b": {"stars": 7, "release": "2.0", "date": "2026-12-01T00:00:00Z"}}
    r = explorar.listing(cards, no, "Todos", project=info)
    assert r["total"] == 2 and [i["name"] for i in r["items"]] == ["Crash", "Zelda"]
    z = r["items"][1]
    assert z["id"] == "b" and [p["id"] for p in z["ports"]] == ["b", "a"]
    assert z["ports"][0]["port"] == "Dos" and z["ports"][0]["about"] == "★ 7 · 2.0 (2026-12) · Linux"
    assert r["items"][0]["ports"] == []
    assert explorar.cats(cards, no, project=info)["total"] == 2
    assert explorar.listing(cards, no, "Todos", 0, "uno", project=info)["items"][0]["ports"]   # buscar un port enseña el juego entero


def test_consola_de_la_lista_mas_fiable(tmp_path, monkeypatch):
    imp = tmp_path / "imports"
    imp.mkdir()
    def put(f, plat, name):
        (imp / f).write_text(json.dumps([{"id": "x-" + f[:3], "name": name, "repo": "u/juego", "platform": plat}]))
    put("00-awesome-decomp.json", "PlayStation 2", "A")
    put("nintendo.json", "GameCube", "Q")
    put("recomplauncher.json", "Xbox", "R")
    monkeypatch.setattr(catalog, "IMPORTS", imp)
    monkeypatch.setattr(catalog, "LOCAL", tmp_path / "no.json")
    monkeypatch.setattr(catalog, "SEED", tmp_path / "no-seed.json")
    [c] = catalog.load()
    assert c["platform"] == "GameCube" and c["name"] == "R" and c["id"] == "x-rec"      # solo cambia la consola


def test_la_actualizacion_guarda_los_datos_de_todos(tmp_path, monkeypatch):
    monkeypatch.setattr(indexers, "known_repos", lambda: {"u/ya"})
    monkeypatch.setattr(agrupar, "FILE", tmp_path / "info.json")
    g = lambda r, **k: {"repo": r, "title": "T", "type": "source-port", "game_key": "k", "stars": 3, "release": "1", "platform": "N64", **k}
    indexers.update({"games": [g("u/ya"), g("u/nuevo")]}, tmp_path / "l.json", info_path=tmp_path / "info.json")
    d = agrupar.load_info()
    assert set(d) == {"u/ya", "u/nuevo"} and d["u/ya"]["stars"] == 3 and d["u/ya"]["game_key"] == "k"


def test_la_consola_de_awesome_manda_al_agrupar():
    cards = [e("a", "Zelda OoT"), e("b", "Zelda OoT", "Switch"), e("c", "Zelda OoT", "PlayStation 3")]
    info = {"u/a": {"platform": "N64"}, "u/c": {"platform": "N64"}}       # «Switch» sin más datos es dónde corre el port
    assert [len(m) for m in agrupar.group(cards, info)] == [3]


def test_un_aparato_de_destino_no_es_una_consola():
    cards = [e("a", "OoT"), e("b", "OoT", "switch2"), e("c", "OoT", "Switch 2"), e("d", "OoT", "PS Vita")]
    assert [len(m) for m in agrupar.group(cards, {"u/b": {"platform": "Switch 2"}})] == [4]
    assert agrupar.console(e("t", "TotK", "Switch"), {}) == ""
    assert agrupar.console(e("t", "TotK", "PC"), {"u/t": {"platform": "Switch"}}) == "Nintendo Switch"


def test_el_nombre_del_port_sale_de_awesome():
    card = e("a", "Zelda OoT")
    assert agrupar.label(card, {"u/a": {"title": "Zelda OoT (Ship of Harkinian)"}}) == "Ship of Harkinian"
    assert agrupar.label(card, {}) == "u/a"
