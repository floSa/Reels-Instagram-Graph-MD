"""Change la catégorie (thème principal) de fiches déjà enrichies, et trace chaque changement.

    uv run python scripts/enrichissement/reclasser.py <vault> <reclassement.json>

Format : {"<id>": {"categorie": "violences policières", "raison": "arrestation par la police"}}
La catégorie remplace themes[0] (les autres thèmes restent), les tags suivent, la
fiche change de dossier. Chaque changement est ajouté à <vault>/reclassements.md.
Lancer ensuite `reels-mailler` (ou appliquer.sh) pour régénérer les pages.
"""
import json
import sys
from datetime import date
from pathlib import Path

from reels_graph_md.enrichir import _remplacer_liste, poser_tags
from reels_graph_md.fiche import identifiant_de, lister, ranger
from reels_graph_md.mailler import _liste, lire_frontmatter, titre_de

vault, demandes = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
fiches = {identifiant_de(c): c for c in lister(vault)}
inconnus = [i for i in demandes if i not in fiches]
assert not inconnus, f"fiches introuvables : {inconnus}"

journal = vault / "reclassements.md"
lignes = [] if journal.exists() else ["# Reclassements\n", "| Date | Reel | Avant | Après | Raison |", "|---|---|---|---|---|"]
changes = 0
for identifiant, d in demandes.items():
    chemin = fiches[identifiant]
    texte = chemin.read_text(encoding="utf-8")
    themes = [t for t in _liste(lire_frontmatter(texte).get("themes")) if t]
    avant, apres = (themes[0] if themes else ""), d["categorie"].strip()
    if avant == apres:
        continue
    themes = [apres] + [t for t in themes[1:] if t != apres]
    texte = poser_tags(_remplacer_liste(texte, "themes", themes), themes)
    chemin.write_text(texte, encoding="utf-8")
    nouveau = ranger(vault, chemin)
    lignes.append(f"| {date.today()} | [[{nouveau.stem}|{titre_de(texte, identifiant)}]] | {avant} | {apres} | {d.get('raison', '')} |")
    changes += 1

if lignes:
    with journal.open("a", encoding="utf-8") as f:
        f.write("\n".join(lignes) + "\n")
print(f"{changes} fiche(s) reclassée(s), tracées dans {journal}")
