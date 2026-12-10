"""Change le titre et la phrase « Les faits » de fiches V3 déjà rangées (après relecture des images).

    uv run python scripts/enrichissement/retitrer.py <vault> <lot.json> [<lot.json> ...]

Format : {"<id>": {"titre": "...", "phrase": "...", "fiable": true}}
`fiable: false` laisse la fiche en `a_verifier`, sinon elle passe à `enrichi`.
Le fichier est renommé d'après le titre, et les liens `[[ancien|...]]` des pages de
catégorie sont mis à jour.
"""
import json
import re
import sys
from pathlib import Path

from reels_graph_md.fiche import identifiant_de, lister, ranger

vault = Path(sys.argv[1])
demandes: dict = {}
for lot in sys.argv[2:]:
    demandes.update(json.loads(Path(lot).read_text(encoding="utf-8")))
fiches = {identifiant_de(c): c for c in lister(vault)}
inconnus = [i for i in demandes if i not in fiches]
assert not inconnus, f"fiches introuvables : {inconnus}"

LIGNE = re.compile(r"^(\| !\[\[reels/[^\n]*?\| \*\*Les faits\*\*<br>)(.*?)(<br><br>.*\|)$", re.MULTILINE)
renommees: list[tuple[str, str, str]] = []
for identifiant, d in demandes.items():
    chemin = fiches[identifiant]
    texte = chemin.read_text(encoding="utf-8")
    titre, phrase = d["titre"].strip(), d["phrase"].strip().replace("|", "\\|").replace("\n", " ")
    assert titre and phrase, f"{identifiant} : titre ou phrase vide"
    texte, n = LIGNE.subn(lambda m: m.group(1) + phrase + m.group(3), texte, count=1)
    assert n == 1, f"{identifiant} : tableau V3 introuvable"
    texte = re.sub(r"^# .*$", lambda _: f"# {titre}", texte, count=1, flags=re.MULTILINE)
    statut = "enrichi" if d.get("fiable", True) else "a_verifier"
    texte = re.sub(r"^statut: \S+$", f"statut: {statut}", texte, count=1, flags=re.MULTILINE)
    chemin.write_text(texte, encoding="utf-8")
    nouveau = ranger(vault, chemin)
    if nouveau != chemin:
        renommees.append((chemin.stem, nouveau.stem, titre))

# Mise à jour des liens vers les fiches renommées.
if renommees:
    for page in vault.rglob("*.md"):
        if any(p.startswith(".") for p in page.relative_to(vault).parts):
            continue
        brut = page.read_text(encoding="utf-8")
        texte = brut
        for ancien, nouveau, titre in renommees:
            texte = texte.replace(f"[[{ancien}|", f"[[{nouveau}|").replace(f"[[{ancien}]]", f"[[{nouveau}|{titre}]]")
        if texte != brut:
            page.write_text(texte, encoding="utf-8")
print(f"{len(demandes)} fiche(s) retitrée(s), {len(renommees)} renommée(s).")
