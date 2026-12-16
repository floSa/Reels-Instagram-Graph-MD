import io
import json
import urllib.parse

import pytest

from reels_graph_md import facebook, live, recolte

JETON = '"DTSGInitialData",[],{"token":"T"}'


def html(*morceaux):
    return "<html><script>" + " ".join(morceaux) + "</script></html>"


def bbox(donnees):
    return json.dumps({"__bbox": {"result": {"data": donnees}}})


def liste(aretes, suivant=None):
    return {"edges": aretes, "page_info": {"has_next_page": bool(suivant), "end_cursor": suivant}}


def groupe(gid, nom):
    return {"node": {"__typename": "SaveList", "id": gid, "collection_title": nom}}


def element(url, titre=""):
    return {"node": {"savable": {"savable_permalink": url, "savable_title": {"text": titre}}}}


PAGES = {
    "https://www.facebook.com/saved/": html(
        JETON,
        bbox({"viewer": {"lists": liste([groupe("1", "Politique")], "c1")}}),
        '{"variables":{"contributorRoles":["OWNER"]},"queryName":"CometSavePrimaryNavigationQuery"}',
    ),
    "https://www.facebook.com/saved/?list_id=1": html(
        JETON,
        f'{{"queryID":"{facebook.DOC_RACINE}","variables":{{"scale":1}}}}',
        bbox({"node": {"items": liste([element("https://www.facebook.com/reel/111/?ref=saved", "Débat")], "p2")}}),
    ),
    "https://www.facebook.com/saved/?list_id=2": html(
        JETON,
        f'{{"queryID":"{facebook.DOC_RACINE}","variables":{{"scale":1}}}}',
        bbox({"node": {"items": liste([element("https://www.facebook.com/reel/111/?ref=saved")])}}),
    ),
}
GRAPHQL = {
    "CometSaveLeftRailPaginationQuery": {"data": {"viewer": {"lists": liste([groupe("2", "Sport")])}}},
    "CometSaveCollectionAllItemsPaginationQuery": {
        "data": {"node": {"items": liste([element("https://www.facebook.com/watch/?ref=saved&v=222", "Vidéo")])}}
    },
}


def faux_facebook(appels):
    def ouvrir(requete, timeout):
        if requete.data:
            corps = dict(urllib.parse.parse_qsl(requete.data.decode()))
            appels.append((corps["fb_api_req_friendly_name"], json.loads(corps["variables"])))
            return io.BytesIO(json.dumps(GRAPHQL[corps["fb_api_req_friendly_name"]]).encode())
        appels.append(requete.full_url)
        return io.BytesIO(PAGES[requete.full_url].encode())

    return ouvrir


def test_lit_toutes_les_collections_et_leurs_elements():
    appels = []
    lus = facebook.lire_enregistres({"c_user": "9", "xs": "x"}, pause=0, ouvrir=faux_facebook(appels))

    par_url = {e["url"]: e for e in lus}
    assert par_url == {
        "https://www.facebook.com/reel/111/": {
            "url": "https://www.facebook.com/reel/111/", "collections": ["1", "2"], "noms": ["Politique", "Sport"],
            "auteur": "", "legende": "Débat",
        },
        "https://www.facebook.com/watch/?v=222": {
            "url": "https://www.facebook.com/watch/?v=222", "collections": ["1"], "noms": ["Politique"],
            "auteur": "", "legende": "Vidéo",
        },
    }
    # La pagination reprend les variables de la page et ajoute curseur et collection.
    assert ("CometSaveLeftRailPaginationQuery", {"contributorRoles": ["OWNER"], "count": 10, "cursor": "c1"}) in appels
    assert ("CometSaveCollectionAllItemsPaginationQuery", {"scale": 1, "count": 10, "cursor": "p2", "id": "1"}) in appels


def test_session_absente_le_dit():
    ouvrir = lambda requete, timeout: io.BytesIO(b"<html>login</html>")
    with pytest.raises(live.ErreurLive, match="reconnecte-toi"):
        facebook.lire_enregistres({"c_user": "9", "xs": "x"}, pause=0, ouvrir=ouvrir)


def test_doc_id_perime_le_dit_et_garde_ce_qui_a_ete_lu(monkeypatch):
    monkeypatch.setitem(GRAPHQL, "CometSaveCollectionAllItemsPaginationQuery", {"errors": [{"message": "unknown doc"}]})
    with pytest.raises(live.ErreurLive, match="doc_id") as exc:
        facebook.lire_enregistres({"c_user": "9", "xs": "x"}, pause=0, ouvrir=faux_facebook([]))
    assert [e["url"] for e in exc.value.partiels] == ["https://www.facebook.com/reel/111/"]


def test_recolte_fusionne_instagram_et_facebook(tmp_path, monkeypatch):
    monkeypatch.setattr(recolte, "session_instagram", lambda: {})
    insta = [{"url": "https://instagram.com/reel/A", "collections": ["77"], "auteur": "x", "legende": ""}]
    fb = lambda: [{"url": "https://www.facebook.com/reel/111/", "collections": ["1"], "noms": ["Politique"], "auteur": "", "legende": "Débat"}]

    nouveaux, erreur = recolte.recolter(tmp_path, aujourdhui="2026-12-07", lire=lambda c, connus: insta, lire_facebook=fb)

    assert erreur is None
    assert nouveaux == ["https://instagram.com/reel/A", "https://www.facebook.com/reel/111/"]
    assert json.loads((tmp_path / "collections.json").read_text(encoding="utf-8")) == {"1": "Politique"}
    magasin = json.loads((tmp_path / "enregistres.json").read_text(encoding="utf-8"))
    assert "noms" not in magasin["https://www.facebook.com/reel/111/"]
    assert "[Politique] https://www.facebook.com/reel/111/" in (tmp_path / "nouveaux.md").read_text(encoding="utf-8")


def test_une_plateforme_en_erreur_n_empeche_pas_l_autre(tmp_path, monkeypatch):
    monkeypatch.setattr(recolte, "session_instagram", lambda: {})

    def insta_429(c, connus):
        raise live.ErreurLive("429")

    fb = lambda: [{"url": "https://www.facebook.com/reel/111/", "collections": ["1"], "noms": ["Politique"], "auteur": "", "legende": ""}]
    nouveaux, erreur = recolte.recolter(tmp_path, lire=insta_429, lire_facebook=fb)

    assert nouveaux == ["https://www.facebook.com/reel/111/"]
    assert erreur == "Instagram : 429"


def test_la_fiche_porte_ses_groupes_en_tags():
    from reels_graph_md import fiche

    texte = fiche.construire(identifiant="fb_1", url="https://facebook.com/reel/1", plateforme="facebook", meta={},
                             transcript="", groupes=["Politique", "Pour plus tard"])
    assert 'groupes: ["Politique", "Pour plus tard"]' in texte
    assert 'tags: ["politique", "pour-plus-tard"]' in texte


def test_la_cible_se_lit_dans_la_recolte_sur_les_deux_plateformes(tmp_path):
    from pathlib import Path
    from reels_graph_md import sync

    recolte_dir = tmp_path / "recolte"
    recolte_dir.mkdir()
    (recolte_dir / "collections.json").write_text(json.dumps({"77": "Politique", "1": "politique", "2": "Sport"}), encoding="utf-8")
    (recolte_dir / "enregistres.json").write_text(json.dumps({
        "https://instagram.com/reel/A": {"collections": ["77"]},
        "https://www.facebook.com/reel/111/": {"collections": ["1", "2"]},
        "https://www.facebook.com/groups/9/permalink/8/": {"collections": ["1"]},  # pas une vidéo : écarté
        "https://instagram.com/reel/B": {"collections": ["2"]},
    }), encoding="utf-8")
    vault = tmp_path / "vault"
    vault.mkdir()

    urls = sync.lire_cible(vault, {"collection": "Politique", "recolte": str(recolte_dir)}, {})

    assert urls == ["https://instagram.com/reel/A", "https://www.facebook.com/reel/111/"]
    assert sync.groupes_de_recolte(recolte_dir)["https://www.facebook.com/reel/111/"] == ["politique", "Sport"]


def test_recolte_relative_au_vault(tmp_path):
    from reels_graph_md import sync
    ailleurs = tmp_path.parent / "ailleurs"
    assert sync.dossier_recolte(tmp_path, {"recolte": ".recolte"}) == tmp_path / ".recolte"
    assert sync.dossier_recolte(tmp_path, {"recolte": str(ailleurs)}) == ailleurs
