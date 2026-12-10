"""Maillage du vault : notes de thème et d'entité, wikilinks, vue graphe.

    uv run reels-mailler --vault ~/Vault

Aucun appel à une IA ici. On relit le frontmatter des fiches — rempli à l'étape
d'enrichissement — et on en dérive mécaniquement le maillage Obsidian.

Différence avec le `graphe.py` de reels-vault, qui reparse un `index.md` rédigé
par le LLM et dépend donc strictement de son format de sortie : la source de
vérité est ici le frontmatter de la fiche elle-même. Si le LLM formate mal, c'est
la fiche qui est fausse, pas le maillage qui casse en silence.

Le script est idempotent : on peut le relancer après chaque lot d'enrichissement.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

MARQUEUR = "## Liens"

# Caractères interdits dans un nom de fichier Obsidian (Windows compris).
INTERDITS = re.compile(r'[\\/:*?"<>|#\^\[\]]')

ENTETE = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n", re.DOTALL)


def lire_frontmatter(texte: str) -> dict[str, object]:
    """Parseur YAML minimal, limité à ce que nos fiches produisent.

    Volontairement pas de dépendance à pyyaml : on n'écrit que des scalaires et
    des listes plates, et on veut que le projet reste installable sans rien.
    """
    correspondance = ENTETE.match(texte)
    if not correspondance:
        return {}

    valeurs: dict[str, object] = {}
    for ligne in correspondance.group(1).splitlines():
        if not ligne.strip() or ligne.lstrip().startswith("#") or ":" not in ligne:
            continue
        cle, _, brut = ligne.partition(":")
        cle, brut = cle.strip(), brut.strip()
        if not cle:
            continue
        if brut.startswith("[") and brut.endswith("]"):
            interieur = brut[1:-1].strip()
            valeurs[cle] = [_dequoter(m) for m in _decouper(interieur) if _dequoter(m)]
        else:
            valeurs[cle] = _dequoter(brut)
    return valeurs


def _decouper(interieur: str) -> list[str]:
    """Découpe une liste YAML inline en respectant les guillemets."""
    morceaux, courant, dans_guillemets = [], [], False
    for caractere in interieur:
        if caractere == '"':
            dans_guillemets = not dans_guillemets
            courant.append(caractere)
        elif caractere == "," and not dans_guillemets:
            morceaux.append("".join(courant))
            courant = []
        else:
            courant.append(caractere)
    if courant:
        morceaux.append("".join(courant))
    return morceaux


def _dequoter(valeur: str) -> str:
    valeur = valeur.strip()
    if len(valeur) >= 2 and valeur[0] == valeur[-1] and valeur[0] in "\"'":
        valeur = valeur[1:-1]
    return valeur.replace('\\"', '"').replace("\\\\", "\\").strip()


def nom_de_note(libelle: str) -> str:
    """Nom de fichier sûr pour une note de thème ou d'entité."""
    propre = INTERDITS.sub("-", libelle).strip(" .-")
    return propre[:80] or "sans-nom"


def titre_de(texte: str, defaut: str) -> str:
    for ligne in texte.splitlines():
        if ligne.startswith("# "):
            return ligne[2:].strip() or defaut
    return defaut


def collecter(source: Path | list[Path]) -> list[dict]:
    """Lit les fiches (un dossier, ou une liste de chemins) et en extrait ce qui sert au maillage."""
    fiches = []
    for chemin in sorted(source.glob("*.md")) if isinstance(source, Path) else source:
        texte = chemin.read_text(encoding="utf-8", errors="ignore")
        entete = lire_frontmatter(texte)
        fiches.append(
            {
                "chemin": chemin,
                "id": chemin.stem,
                "titre": titre_de(texte, chemin.stem),
                "themes": [t for t in _liste(entete.get("themes")) if t],
                "entites": [e for e in _liste(entete.get("entites")) if e],
                "groupes": [g for g in _liste(entete.get("groupes")) if g],
                "texte": texte,
            }
        )
    return fiches


def _liste(valeur: object) -> list[str]:
    if isinstance(valeur, list):
        return [str(v).strip() for v in valeur]
    if isinstance(valeur, str) and valeur.strip():
        return [m.strip() for m in valeur.split(",") if m.strip()]
    return []


def ecrire_note_index(dossier: Path, libelle: str, fiches: list[dict], genre: str) -> Path:
    """La page d'un thème, dans le dossier du thème : les liens vers tous ses reels."""
    dossier.mkdir(parents=True, exist_ok=True)
    chemin = dossier / f"{nom_de_note(libelle)}.md"

    lignes = [
        "---",
        f'type: "{genre}"',
        f'libelle: "{libelle}"',
        f"nb_reels: {len(fiches)}",
        "---",
        "",
        f"# {libelle}",
        "",
        f"{len(fiches)} reel{'s' if len(fiches) > 1 else ''}.",
        "",
    ]
    for f in sorted(fiches, key=lambda f: f["titre"].lower()):
        lignes.append(f"- [[{f['id']}|{f['titre']}]]")

    chemin.write_text("\n".join(lignes) + "\n", encoding="utf-8")
    return chemin


def poser_liens(f: dict, avec_page: set[str] | None = None) -> bool:
    """Ajoute (ou remplace) la section `## Liens` de la fiche. True si modifiée.

    `avec_page` : thèmes qui ont une page ; les autres ne sont pas liés (lien mort), ils restent en tags.
    """
    # 1 reel = 1 seul lien parent (sa catégorie principale themes[0]) pour garder un graphe en arbre pur.
    principal = f["themes"][0] if f["themes"] else None
    if not principal or (avec_page is not None and principal not in avec_page):
        return False

    ancien = f["texte"]
    # Fiche V3 : la catégorie vit dans le tableau vidéo | faits, pas dans une section « Liens ».
    ligne_tableau = re.search(r"^\| !\[\[reels/.*\|$", ancien, re.MULTILINE)
    if ligne_tableau:
        ligne = ligne_tableau.group(0)
        if "Catégorie : [[" in ligne:
            nouvelle = re.sub(r"Catégorie : \[\[[^\]]*\]\]", f"Catégorie : [[{principal}]]", ligne, count=1)
        else:
            nouvelle = ligne[:-2] + f"<br><br>Catégorie : [[{principal}]] |"
        texte = ancien.replace(ligne, nouvelle, 1)
        if texte == ancien:
            return False
        f["chemin"].write_text(texte, encoding="utf-8")
        f["texte"] = texte
        return True

    nouveau = f"{MARQUEUR}\n\nCatégorie : [[{principal}]]\n\n"

    # Idempotence : on retire la section précédente, où qu'elle soit, avant de la reposer.
    # Elle va sous le résumé, avant le corps : en fin de fiche, après le transcript, personne ne la voit.
    texte = re.sub(rf"^{MARQUEUR}\n.*?(?=^## |\Z)", "", ancien, count=1, flags=re.MULTILINE | re.DOTALL)
    position = texte.find("\n## ")
    if position != -1:
        texte = texte[: position + 1] + nouveau + texte[position + 1 :]
    else:
        texte = texte.rstrip() + "\n\n" + nouveau
    texte = texte.rstrip() + "\n"
    if texte == ancien:
        return False

    f["chemin"].write_text(texte, encoding="utf-8")
    f["texte"] = texte
    return True


def mailler(vault: Path) -> tuple[int, int, int, int]:
    """Génère les notes de thème et pose les liens.

    Retourne (fiches lues, thèmes, fiches modifiées, fiches sans thème).
    """
    from .fiche import HORS, dossier_de, groupe_principal, lister  # import local : fiche importe mailler

    fiches = collecter(lister(vault))
    # Arborescence <groupe>/<thème>/ : le groupe (la collection, ex. Politique) contient ses thèmes.
    par_theme: dict[tuple[str, str], list[dict]] = defaultdict(list)
    # Un reel n'est que dans le dossier de son thème principal ; la page du thème liste ce dossier, rien
    # de plus. Les thèmes secondaires restent en tags.
    for f in fiches:
        if f["themes"]:
            par_theme[(groupe_principal(f["groupes"]), f["themes"][0])].append(f)

    pages = set()
    for (groupe, libelle), membres in par_theme.items():
        dossier = dossier_de(vault, groupe, libelle)
        # La page porte le nom de son dossier (« Hors Politique » pour HORS).
        pages.add(ecrire_note_index(dossier, dossier.name if libelle == HORS else libelle, membres, "theme"))
    for groupe in {g for g, t in par_theme if g and t != HORS}:
        themes = sorted((t, len(m)) for (g, t), m in par_theme.items() if g == groupe and t != HORS)
        page = vault / nom_de_note(groupe) / f"{nom_de_note(groupe)}.md"
        page.write_text(
            f'---\ntype: "groupe"\nlibelle: "{groupe}"\n---\n\n# {groupe}\n\n{len(themes)} thèmes.\n\n'
            + "".join(f"- [[{nom_de_note(t)}|{t}]] ({n})\n" for t, n in themes),
            encoding="utf-8",
        )
        pages.add(page)

    # Pages de liens des thèmes disparus ou déplacés, puis dossiers restés vides.
    for page in vault.rglob("*.md"):
        tete = page.read_text(encoding="utf-8", errors="ignore")[:200]
        if page.stem == page.parent.name and page not in pages and re.search(r'^type: "(theme|groupe)"', tete, re.M):
            page.unlink()
    for dossier in sorted((d for d in vault.rglob("*") if d.is_dir()), key=lambda d: -len(d.parts)):
        if not dossier.relative_to(vault).parts[0].startswith(".") and dossier.name not in ("fiches", "reels") \
                and not any(dossier.iterdir()):
            dossier.rmdir()

    avec_page = {t for _, t in par_theme} - {HORS}  # sa page s'appelle « Hors <groupe> », pas de lien
    modifiees = sum(1 for f in fiches if poser_liens(f, avec_page))
    sans_theme = sum(1 for f in fiches if not f["themes"])
    return len(fiches), len(par_theme), modifiees, sans_theme


def main() -> int:
    parseur = argparse.ArgumentParser(
        prog="reels-mailler",
        description="Génère les notes de thème et d'entité du vault, et pose les wikilinks.",
    )
    parseur.add_argument("--vault", default=str(Path.home() / "Vault"))
    args = parseur.parse_args()

    from .fiche import lister

    vault = Path(args.vault).expanduser()
    if not lister(vault):
        print(f"Aucune fiche dans {vault}.", file=sys.stderr)
        return 2

    lues, themes, modifiees, sans_theme = mailler(vault)
    print(f"{lues} fiches lues.")
    print(f"{themes} thèmes.")
    print(f"{modifiees} fiches mises à jour.")
    if sans_theme:
        print(f"{sans_theme} fiches sans thème — elles n'ont pas encore été enrichies (étape 8).")
    return 0

if __name__ == "__main__":
    sys.exit(main())
