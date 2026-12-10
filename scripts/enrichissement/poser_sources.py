"""Pose la section « Sources de presse » dans les fiches V3 à partir des JSON des chercheurs.

    uv run python scripts/enrichissement/poser_sources.py --vault ~/Vault-Reels --sorties <dossier> [--essai]

Chaque JSON : {"<id>": [{"titre": "...", "media": "...", "url": "https://..."}]}. Liste vide = pas de section.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from reels_graph_md.fiche import lister
from reels_graph_md.mailler import lire_frontmatter
from reels_graph_md.refonte import poser_sources


def _propres(brutes: list[dict]) -> list[tuple[str, str, str]]:
    """Garde les entrées complètes et en https, sans doublon d'URL, 3 au plus."""
    vues, sources = set(), []
    for s in brutes:
        titre, media, url = (str(s.get(k) or "").strip() for k in ("titre", "media", "url"))
        if not (titre and media and url.startswith("https://")) or url in vues:
            continue
        vues.add(url)
        sources.append((re.sub(r"[\[\]]", "", titre), media, url))
    return sources[:3]


def main() -> int:
    parseur = argparse.ArgumentParser()
    parseur.add_argument("--vault", required=True)
    parseur.add_argument("--sorties", required=True)
    parseur.add_argument("--exclure", help="fichier d'ids (un par ligne) dont les sources sont jugées trop indirectes")
    parseur.add_argument("--essai", action="store_true")
    args = parseur.parse_args()

    vault = Path(args.vault).expanduser()
    par_id = {}
    for dossier in Path(args.sorties).glob("lot_*.json"):
        par_id.update(json.loads(dossier.read_text(encoding="utf-8")))

    if args.exclure:
        for ligne in Path(args.exclure).read_text(encoding="utf-8").split():
            par_id.pop(ligne, None)

    posees = vides = absentes = 0
    for chemin in lister(vault):
        texte = chemin.read_text(encoding="utf-8")
        identifiant = lire_frontmatter(texte).get("id")
        if identifiant not in par_id:
            absentes += 1
            continue
        sources = _propres(par_id[identifiant])
        nouveau = poser_sources(texte, sources)
        posees += bool(sources)
        vides += not sources
        if nouveau != texte and not args.essai:
            chemin.write_text(nouveau, encoding="utf-8")
    print(f"avec sources : {posees} | sans source : {vides} | fiches hors lots : {absentes}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
