from hub import ui


def test_el_nombre_que_se_busca_es_el_del_juego():
    s = lambda n: ui.UI.search_name({"name": n})
    assert s("Ninja Gaiden Black Recomp") == "Ninja Gaiden Black"
    assert s("God of War Native PC") == "God of War"
    assert s("Need for Speed: Most Wanted Recompiled") == "Need for Speed: Most Wanted"
    assert s("BT4 Tag Team Decomp") == "BT4 Tag Team"
    assert s("God of War (2005)") == "God of War"
    assert s("CTR Nitro-Fueled Online") == "CTR Nitro-Fueled Online"
    assert s("Recomp") == "Recomp"
