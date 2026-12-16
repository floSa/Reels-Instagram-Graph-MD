"""Lecture des enregistrés Facebook, avec leurs collections (nommées).

Même session Firefox que pour Instagram (cookies `c_user`, `xs`). Aucune API
officielle : on lit ce que lit la page `facebook.com/saved/` elle-même.

- La page `/saved/` contient le jeton `fb_dtsg` et la première page des
  collections (`SaveList` : identifiant + nom) ; la suite se lit en GraphQL.
- La page `/saved/?list_id=ID` contient les 10 premiers éléments de la
  collection ; la suite se lit en GraphQL, 10 par 10.

Les `doc_id` ci-dessous sont ceux des requêtes de l'interface web (trouvés dans
ses bundles JS, décembre 2026). Si Facebook les change, la lecture échoue avec
un message qui le dit : il faut les retrouver (`__d("<Nom>_facebookRelayOperation"`).

Lecture complète à chaque passage (~40 requêtes pour 270 éléments) : Facebook
n'a pas montré de rate-limit à ce rythme, et ça suit les déplacements entre
collections sans option `--tout`.
"""

from __future__ import annotations

import json
import re
import shutil
import sqlite3
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from .live import ErreurLive

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:146.0) Gecko/20100101 Firefox/146.0"
DOC_RAIL = "27602599562734455"  # CometSaveLeftRailPaginationQuery
DOC_RACINE = "29839212805697090"  # CometSaveCollectionRootQuery (variables lues dans la page)
DOC_ELEMENTS = "29280741214928566"  # CometSaveCollectionAllItemsPaginationQuery
ESSAIS_RESEAU = 5
ATTENTE_RESEAU = 15.0


def cookies_facebook(profil: Path) -> dict[str, str]:
    """Cookies Facebook du profil Firefox. La base est copiée : Firefox n'a pas à être fermé."""
    copie = Path(tempfile.mkdtemp()) / "cookies.sqlite"
    try:
        shutil.copy(profil / "cookies.sqlite", copie)
        wal = profil / "cookies.sqlite-wal"
        if wal.exists():
            shutil.copy(wal, copie.with_name("cookies.sqlite-wal"))
        con = sqlite3.connect(copie)
        cookies = dict(con.execute("SELECT name, value FROM moz_cookies WHERE host LIKE '%facebook.com'"))
        con.close()
    finally:
        shutil.rmtree(copie.parent, ignore_errors=True)
    if "c_user" not in cookies or "xs" not in cookies:
        raise ErreurLive("Pas de session Facebook dans ce profil Firefox : connecte-toi sur facebook.com.")
    return cookies


def url_propre(url: str) -> str:
    """Retire le `ref=saved` ajouté par la page des enregistrés : une même vidéo garde une seule adresse."""
    morceaux = urllib.parse.urlsplit(url)
    requete = [(k, v) for k, v in urllib.parse.parse_qsl(morceaux.query, keep_blank_values=True) if k != "ref"]
    return urllib.parse.urlunsplit(morceaux._replace(query=urllib.parse.urlencode(requete)))


def connexions(o):
    """Toutes les listes paginées (`edges` + `page_info`) d'une réponse, à n'importe quelle profondeur."""
    if isinstance(o, dict):
        if isinstance(o.get("edges"), list) and "page_info" in o:
            yield o
        for v in o.values():
            yield from connexions(v)
    elif isinstance(o, list):
        for v in o:
            yield from connexions(v)


def champ(o, cle):
    """Première valeur non vide de `cle`, à n'importe quelle profondeur."""
    if isinstance(o, dict):
        if o.get(cle):
            return o[cle]
        o = list(o.values())
    if isinstance(o, list):
        for v in o:
            r = champ(v, cle)
            if r:
                return r
    return None


def blocs_precharges(html: str):
    """Données que la page embarque déjà (`{"__bbox": …}`)."""
    for m in re.finditer(r'\{"__bbox"', html):
        try:
            yield json.JSONDecoder().raw_decode(html[m.start():])[0]
        except ValueError:
            pass


def objet_apres(html: str, cle: str, avant: int | None = None) -> dict:
    """L'objet JSON qui suit `cle` dans la page (la dernière occurrence avant `avant` si donné)."""
    i = html.find(cle) if avant is None else html.rfind(cle, 0, avant) if avant >= 0 else -1
    if i < 0:
        raise ErreurLive(f"Facebook : `{cle}` absent de la page — l'interface a changé, voir facebook.py.")
    return json.JSONDecoder().raw_decode(html[i + len(cle):])[0]


def collections_de(donnees) -> tuple[dict[str, str], dict | None]:
    """Collections (`SaveList`) trouvées dans une réponse, et la pagination de leur liste."""
    noms, pagination = {}, None
    for c in connexions(donnees):
        noeuds = [e.get("node") or {} for e in c["edges"]]
        if noeuds and all(n.get("__typename") == "SaveList" for n in noeuds):
            noms.update({n["id"]: n.get("collection_title") or n["id"] for n in noeuds})
            pagination = c["page_info"]
    return noms, pagination


def lire_enregistres(cookies: dict[str, str], *, pause: float = 2.0, ouvrir=urllib.request.urlopen) -> list[dict]:
    """Tous les enregistrements : url, collections (identifiants), noms (des collections), légende, auteur."""
    cookie = "; ".join(f"{k}={v}" for k, v in cookies.items())
    trouves: dict[str, dict] = {}

    def demander(requete: urllib.request.Request) -> str:
        for essai in range(ESSAIS_RESEAU + 1):
            try:
                with ouvrir(requete, timeout=60) as reponse:
                    return reponse.read().decode("utf-8", "ignore")
            except urllib.error.HTTPError as exc:
                raise ErreurLive(f"Facebook a répondu {exc.code}.", list(trouves.values())) from exc
            except OSError as exc:
                if essai == ESSAIS_RESEAU:
                    raise ErreurLive(f"Réseau : {exc}. Relance la commande.", list(trouves.values())) from exc
                print(f"  réseau : {exc} — nouvel essai {essai + 1}/{ESSAIS_RESEAU}", file=sys.stderr, flush=True)
                time.sleep(ATTENTE_RESEAU)

    def page(url: str) -> str:
        html = demander(urllib.request.Request(url, headers={
            "Cookie": cookie, "Accept": "text/html", "Accept-Language": "fr-FR,fr;q=0.9", "User-Agent": UA,
            "Sec-Fetch-Dest": "document", "Sec-Fetch-Mode": "navigate", "Sec-Fetch-Site": "none",
        }))
        if '"DTSGInitialData"' not in html:
            raise ErreurLive("Facebook a renvoyé une page sans session : reconnecte-toi sur facebook.com dans Firefox.", list(trouves.values()))
        return html

    def graphql(nom: str, doc: str, variables: dict, dtsg: str) -> dict:
        corps = urllib.parse.urlencode({
            "av": cookies["c_user"], "__user": cookies["c_user"], "__a": "1", "fb_dtsg": dtsg,
            "fb_api_caller_class": "RelayModern", "fb_api_req_friendly_name": nom,
            "variables": json.dumps(variables), "server_timestamps": "true", "doc_id": doc,
        }).encode()
        time.sleep(pause)
        texte = demander(urllib.request.Request("https://www.facebook.com/api/graphql/", data=corps, headers={
            "Cookie": cookie, "Content-Type": "application/x-www-form-urlencoded", "User-Agent": UA,
            "Origin": "https://www.facebook.com", "Referer": "https://www.facebook.com/saved/", "Accept": "*/*",
            "Sec-Fetch-Dest": "empty", "Sec-Fetch-Mode": "cors", "Sec-Fetch-Site": "same-origin", "X-FB-Friendly-Name": nom,
        }))
        try:
            reponse = json.loads(texte.splitlines()[0])
        except (ValueError, IndexError) as exc:
            raise ErreurLive(f"Facebook : réponse illisible à {nom}.", list(trouves.values())) from exc
        if reponse.get("errors") and not reponse.get("data"):
            raise ErreurLive(f"Facebook refuse {nom} : {reponse['errors'][0].get('message', '')[:200]} — doc_id à revoir ?", list(trouves.values()))
        return reponse

    def jeton(html: str) -> str:
        return objet_apres(html, '"DTSGInitialData",[],')["token"]

    # 1. Les collections : la première page est dans le HTML, la suite par GraphQL.
    html = page("https://www.facebook.com/saved/")
    dtsg = jeton(html)
    groupes, pagination = {}, None
    for bloc in blocs_precharges(html):
        noms, p = collections_de(bloc)
        groupes.update(noms)
        pagination = p or pagination
    while pagination and pagination.get("has_next_page"):
        navigation = objet_apres(html, '"variables":', html.find('"queryName":"CometSavePrimaryNavigationQuery"'))
        noms, pagination = collections_de(graphql("CometSaveLeftRailPaginationQuery", DOC_RAIL,
                                                  dict(navigation, count=10, cursor=pagination["end_cursor"]), dtsg).get("data"))
        groupes.update(noms)

    # 2. Le contenu de chaque collection.
    for gid, nom in groupes.items():
        html = page(f"https://www.facebook.com/saved/?list_id={gid}")
        dtsg = jeton(html)
        m_racine = re.search(r'CometSaveCollectionRootQuery[^}]*"queryID":"\d+","variables":', html)
        cle_racine = m_racine.group(0) if m_racine else f'"queryID":"{DOC_RACINE}","variables":'
        racine = objet_apres(html, cle_racine)
        liste = next((c for bloc in blocs_precharges(html) for c in connexions(bloc)
                      if c["edges"] and champ(c["edges"][0], "savable_permalink")), None)
        while liste:
            for arete in liste["edges"]:
                lien = champ(arete, "savable_permalink")
                if not lien:
                    continue
                titre = champ(arete, "savable_title")
                e = trouves.setdefault(url_propre(lien), {"url": url_propre(lien), "collections": [], "noms": [], "auteur": "",
                                                          "legende": (titre.get("text") or "") if isinstance(titre, dict) else ""})
                if gid not in e["collections"]:
                    e["collections"].append(gid)
                    e["noms"].append(nom)
            if not liste["page_info"].get("has_next_page"):
                break
            reponse = graphql("CometSaveCollectionAllItemsPaginationQuery", DOC_ELEMENTS,
                              dict(racine, count=10, cursor=liste["page_info"]["end_cursor"], id=gid), dtsg)
            liste = next(connexions(reponse.get("data")), None)
            if liste is None:
                raise ErreurLive(f"Facebook : pagination de « {nom} » illisible — doc_id à revoir ?", list(trouves.values()))
    return list(trouves.values())
