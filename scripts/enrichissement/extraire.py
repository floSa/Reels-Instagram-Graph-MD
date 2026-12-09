"""Découpe les fiches à enrichir en paquets texte, un par rédacteur.

    uv run python scripts/enrichissement/extraire.py <vault> <dossier_paquets> [taille=25] [--tout]

Par défaut : les fiches brutes (statut: brut). `--tout` : toutes les fiches,
pour réenrichir le vault entier (nouvelles consignes, nouvelles catégories).
Chaque paquet donne, par fiche : identifiant, auteur, fiabilité, URL, légende,
transcript (tronqué) et texte à l'écran (OCR). Le rédacteur (LLM) en tire un lot
JSON selon consignes.md, appliqué ensuite par appliquer.sh.
"""
import re
import sys
from pathlib import Path

from reels_graph_md.fiche import identifiant_de, lister

args = [a for a in sys.argv[1:] if a != "--tout"]
tout = "--tout" in sys.argv
vault, sortie = Path(args[0]), Path(args[1])
taille = int(args[2]) if len(args) > 2 else 25
sortie.mkdir(parents=True, exist_ok=True)
for ancien in sortie.glob("paquet_*.txt"):
    ancien.unlink()

OCR = "Texte à l'écran"


def section(texte: str, titre: str) -> str:
    m = re.search(rf"^## {re.escape(titre)}\n(.*?)(?=^## |\Z)", texte, re.M | re.S)
    return m.group(1).strip() if m else ""


blocs = []
for f in lister(vault):
    t = f.read_text(encoding="utf-8")
    if not tout and not re.search(r"^statut: brut$", t, re.M):
        continue
    champ = lambda k: (re.search(rf"^{k}: (.*)$", t, re.M) or [None, ""])[1]
    transcript = "\n".join(l[:300] for l in section(t, "Transcript").splitlines()[:80])
    blocs.append(
        f"=== {identifiant_de(f, t)} | auteur {champ('auteur')} | fiabilité {champ('fiabilite')} | {champ('source')}\n"
        f"--- légende\n{section(t, 'Légende du post')[:1500]}\n"
        f"--- transcript\n{transcript}\n"
        f"--- texte à l'écran\n{section(t, OCR)[:1500]}\n"
    )

for i in range(0, len(blocs), taille):
    (sortie / f"paquet_{i // taille + 1:02d}.txt").write_text("\n".join(blocs[i:i + taille]), encoding="utf-8")
print(f"{len(blocs)} fiche(s) à enrichir, {(len(blocs) + taille - 1) // taille} paquet(s) dans {sortie}")
