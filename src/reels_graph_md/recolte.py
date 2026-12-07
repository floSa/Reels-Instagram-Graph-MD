"""Récolte hebdomadaire : l'adresse de chaque reel enregistré et sa collection.

    uv run reels-urls --dossier ~/Documents/Enregistres-Reels

Instagram puis Facebook (même profil Firefox, `--sans-facebook` pour s'en passer).
Les noms des collections Facebook s'écrivent seuls dans `collections.json`.

Rien n'est téléchargé ni transcrit : cette commande ne fait que tenir à jour la
liste des enregistrements, avec les collections où ils sont rangés. C'est elle que
la tâche hebdomadaire lance. Les vidéos, c'est `reels-sync`, séparément.

Écrit dans le dossier :

- `enregistres.json` : tout, source de vérité (url -> collections, auteur, légende, vu_le) ;
- `enregistres.csv`  : la même chose lisible dans un tableur ;
- `nouveaux.md`      : ce que la dernière récolte a trouvé de nouveau ;
- `collections.json` : nom de chaque collection (`{"1314…": "politique"}`), à remplir une fois.

Incrémental : la lecture s'arrête à la première page sans nouveauté, donc une récolte
hebdomadaire coûte une requête. Sur un 429, ce qui a été lu est conservé.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import date
from pathlib import Path

from . import facebook, live, ytdlp
from .statut import lire_json
from .sync import session_instagram


def noms_de_collections(dossier: Path) -> dict[str, str]:
    return lire_json(dossier / "collections.json")


def session_facebook_et_lecture() -> list[dict]:
    profils = ytdlp.profils_firefox_windows() if ytdlp.sous_wsl() else []
    if not profils:
        raise live.ErreurLive("Aucun profil Firefox trouvé pour lire la session Facebook.")
    return facebook.lire_enregistres(facebook.cookies_facebook(profils[0]))


def recolter(
    dossier: Path, *, tout: bool = False, aujourdhui: str | None = None, lire=None, lire_facebook=None
) -> tuple[list[str], str | None]:
    """Met à jour les fichiers du dossier. Retourne (URLs nouvelles, message d'erreur éventuel).

    `lire_facebook` (sans argument, rend des enregistrements avec `noms`) ajoute Facebook ;
    absent, seul Instagram est lu. Une erreur d'une plateforme n'empêche pas l'autre.
    """
    aujourdhui = aujourdhui or date.today().isoformat()
    dossier.mkdir(parents=True, exist_ok=True)
    magasin = lire_json(dossier / "enregistres.json")

    # Une lecture complète interrompue reprend à sa dernière page au lieu de tout relire.
    reprise = dossier / "curseur.txt"
    debut = reprise.read_text(encoding="utf-8").strip() if tout and reprise.exists() else ""

    erreur = None
    try:
        lus = (lire or live.lire_enregistres)(
            session_instagram(), connus=None if tout else set(magasin), **({"curseur": debut} if debut else {})
        )
        if tout:
            reprise.unlink(missing_ok=True)
    except live.ErreurLive as exc:
        lus, erreur = exc.partiels, str(exc)
        if tout and exc.curseur:
            reprise.write_text(exc.curseur, encoding="utf-8")
            erreur += " La relance avec --tout reprendra où la lecture s'est arrêtée."
        erreur = f"Instagram : {erreur}"

    if lire_facebook:
        try:
            lus_fb = lire_facebook()
        except live.ErreurLive as exc:
            lus_fb = exc.partiels
            erreur = " ; ".join(filter(None, [erreur, f"Facebook : {exc}"]))
        # Facebook donne le nom des collections : collections.json se remplit tout seul.
        noms = noms_de_collections(dossier)
        for e in lus_fb:
            noms.update(zip(e["collections"], e.pop("noms")))
        (dossier / "collections.json").write_text(json.dumps(noms, ensure_ascii=False, indent=1), encoding="utf-8")
        lus = list(lus) + lus_fb

    nouveaux = []
    for e in lus:
        if e["url"] not in magasin:
            nouveaux.append(e["url"])
            magasin[e["url"]] = {"vu_le": aujourdhui}
        magasin[e["url"]].update({k: e[k] for k in ("collections", "auteur", "legende")})

    (dossier / "enregistres.json").write_text(json.dumps(magasin, ensure_ascii=False, indent=1), encoding="utf-8")
    noms = noms_de_collections(dossier)
    with (dossier / "enregistres.csv").open("w", newline="", encoding="utf-8-sig") as f:
        ecrivain = csv.writer(f, delimiter=";")
        ecrivain.writerow(["url", "collections", "noms", "auteur", "vu_le", "legende"])
        for url, e in magasin.items():
            ids = e.get("collections", [])
            ecrivain.writerow([url, " ".join(ids), " + ".join(noms.get(i, "?") for i in ids), e.get("auteur", ""), e.get("vu_le", ""), e.get("legende", "").replace("\n", " ")])

    lignes = [f"# Nouveaux enregistrements — {aujourdhui}", "", f"{len(nouveaux)} nouveau(x), {len(magasin)} au total.", ""]
    for url in nouveaux:
        e = magasin[url]
        etiquettes = ", ".join(noms.get(i, i) for i in e.get("collections", [])) or "hors collection"
        lignes.append(f"- [{etiquettes}] {url} — {e.get('auteur', '')}")
    (dossier / "nouveaux.md").write_text("\n".join(lignes) + "\n", encoding="utf-8")
    return nouveaux, erreur


def main() -> int:
    parseur = argparse.ArgumentParser(prog="reels-urls", description="Récolte les URL des reels enregistrés (Instagram et Facebook) avec leurs collections.")
    parseur.add_argument("--dossier", required=True)
    parseur.add_argument("--tout", action="store_true", help="Instagram : relire tous les enregistrements (première fois, ou collections réorganisées)")
    parseur.add_argument("--sans-facebook", action="store_true", help="ne lire qu'Instagram")
    args = parseur.parse_args()

    dossier = Path(args.dossier).expanduser()
    nouveaux, erreur = recolter(dossier, tout=args.tout, lire_facebook=None if args.sans_facebook else session_facebook_et_lecture)
    total = len(lire_json(dossier / "enregistres.json"))
    print(f"{len(nouveaux)} nouveau(x) reel(s), {total} enregistrements au total → {dossier}")
    if erreur:
        print(f"Arrêt : {erreur}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
