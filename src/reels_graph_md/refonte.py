"""Refonte des fiches au format V2 (voir docs/FORMAT_FICHE_V2.md).

    uv run python -m reels_graph_md.refonte --vault ~/Vault-Reels --groupe Politique [--essai]

Mise en page : l'essentiel d'abord (titre, faits, vidéo compacte, lien du post), puis
le détail. Plus de légende, plus d'horodatage ni de tableau d'entités dans la page ;
le texte à l'écran et le transcript deviennent un bloc de texte propre.

Rien n'est perdu : les versions brutes (transcript horodaté, texte à l'écran en
lignes) sont rangées dans `<vault>/.sources/` (dossier caché pour Obsidian).
"""

from __future__ import annotations

import argparse
import logging
import re
import sys
from difflib import SequenceMatcher
from pathlib import Path

from .fiche import lister
from .mailler import lire_frontmatter

LOGGER = logging.getLogger(__name__)

LIMITE_OCR = 800
RIEN = "*(rien d'exploitable)*"
AUCUN_OCR = "*(aucun texte à l'écran)*"
HORODATAGE = re.compile(r"\s*\[(?:\d+:)?\d{1,2}:\d{2}\]")
DEBUT_HORODATAGE = re.compile(r"^\s*\[(?:\d+:)?\d{1,2}:\d{2}\]\s*[—-]?\s*")
BRUIT_OCR = re.compile(r"[A-Za-zÀ-ÿ]\d[A-Za-zÀ-ÿ]")


def retirer_horodatages(texte: str) -> str:
    """Supprime les repères `[mm:ss]` d'un texte courant."""
    propre = HORODATAGE.sub("", texte)
    return re.sub(r"[ \t]+([.,;:!?])", r"\1", propre).strip()


def transcript_propre(brut: str) -> str:
    """Transcript horodaté ligne à ligne -> un seul bloc de texte."""
    lignes = [DEBUT_HORODATAGE.sub("", ligne).strip() for ligne in brut.splitlines()]
    return re.sub(r"\s+", " ", " ".join(ligne for ligne in lignes if ligne)).strip()


def _majuscules(texte: str) -> bool:
    lettres = [c for c in texte if c.isalpha()]
    return bool(lettres) and sum(c.isupper() for c in lettres) / len(lettres) > 0.6


def _phrase_case(texte: str) -> str:
    texte = texte.lower()
    texte = re.sub(r"(^|[.!?]\s+)([a-zà-ÿ])", lambda m: m.group(1) + m.group(2).upper(), texte)
    return texte


def ocr_propre(brut: str, noms: list[str], limite: int = LIMITE_OCR) -> str:
    """Texte à l'écran en lignes -> un paragraphe concis, sans bruit ni majuscules criardes.

    `noms` : entités de la fiche, pour remettre leurs majuscules après passage en minuscules.
    """
    retenues: list[str] = []
    for ligne in brut.splitlines():
        ligne = " ".join(ligne.split())
        if ligne == AUCUN_OCR or len(ligne) < 4 or not re.search(r"[A-Za-zÀ-ÿ]{2}", ligne):
            continue
        if BRUIT_OCR.search(ligne):
            continue
        cle = ligne.lower()
        if any(cle == r.lower() or SequenceMatcher(None, cle, r.lower()).ratio() > 0.85 for r in retenues):
            continue
        retenues.append(ligne)
    if not retenues:
        return ""

    texte = " ".join(retenues)
    if _majuscules(texte):
        texte = _phrase_case(texte)
    for nom in sorted(noms, key=len, reverse=True):
        if len(nom) >= 3:
            texte = re.sub(rf"(?<!\w){re.escape(nom)}(?!\w)", nom, texte, flags=re.IGNORECASE)
    if len(texte) > limite:
        texte = texte[:limite].rsplit(" ", 1)[0] + " […]"
    return texte


def redondant(ocr: str, transcript: str, seuil: float = 0.7) -> bool:
    """Vrai si le texte à l'écran ne fait que répéter le transcript (sous-titres incrustés)."""
    mots = {m.lower() for m in re.findall(r"\w{4,}", ocr)}
    connus = {m.lower() for m in re.findall(r"\w{4,}", transcript)}
    return bool(mots) and len(mots & connus) / len(mots) >= seuil


def _sections(corps: str) -> dict[str, str]:
    reperes = list(re.finditer(r"^## (.+?)\s*$", corps, re.MULTILINE))
    return {
        m.group(1): corps[m.end() : reperes[i + 1].start() if i + 1 < len(reperes) else None].strip()
        for i, m in enumerate(reperes)
    }


def _utile(texte: str) -> str:
    return "" if not texte or texte.startswith("*(") else texte


SCHEMA_URL = re.compile(r"^https?://(www\.)?")
CATEGORIE = re.compile(r"Catégorie : (\[\[[^\]]+\]\])")


def _infos(fm: dict, url: str, categorie: str) -> list[str]:
    """Lignes d'appoint de la colonne de droite : catégorie, lien, date · durée · plateforme, thèmes.

    Volontairement sans auteur ni entités : la fiche ne cite pas le présentateur.
    """
    lignes = [f"Catégorie : {categorie}"] if categorie else []
    if url:
        lignes.append(f"[{SCHEMA_URL.sub('', url)}]({url})")
    duree = fm.get("duree_s")
    morceaux = [
        str(fm.get("date_publication") or ""),
        f"{int(duree) // 60} min {int(duree) % 60:02d} s" if str(duree or "").isdigit() else "",
        str(fm.get("plateforme") or ""),
    ]
    if any(morceaux):
        lignes.append(" · ".join(x for x in morceaux if x))
    if fm.get("themes"):
        lignes.append("**Thèmes** : " + ", ".join(fm["themes"]))
    return lignes


def bloc_haut(phrase: str, video: str, url: str, fm: dict | None = None, categorie: str = "") -> list[str]:
    """Faits + vidéo + infos : une ligne à deux colonnes (vidéo | texte), pour moins défiler.

    Sans vidéo, on garde l'encart simple. La largeur du cadre vidéo est fixée par le CSS du vault.
    """
    infos = _infos(fm or {}, url, categorie)
    if not video:
        return ["> [!abstract] Les faits", f"> {phrase}", ""]
    faits = "**Les faits**<br>" + phrase.replace("|", "\\|").replace("\n", " ")
    cellule = "<br><br>".join([faits] + (["<br>".join(infos)] if infos else []))
    return ["| | |", "|---|---|", f"| ![[{video}]] | {cellule} |", ""]


def _ranger(vault: Path | None, identifiant: str, dossier: str, contenu: str) -> None:
    """Garde la version brute (rien n'est perdu) dans `<vault>/.sources/<dossier>/`."""
    if vault is not None and identifiant and contenu:
        cible = vault / ".sources" / dossier / f"{identifiant}.txt"
        cible.parent.mkdir(parents=True, exist_ok=True)
        cible.write_text(contenu + "\n", encoding="utf-8")


def _liste_sources(sources: list[tuple[str, str, str]]) -> list[str]:
    """`(titre, média, url)` -> section « Sources de presse » (vide s'il n'y en a pas)."""
    if not sources:
        return []
    return ["## Sources de presse", ""] + [f"- [{t}]({u}) — {m}" for t, m, u in sources] + [""]


# Mise en page V2 empilée : encart « Les faits », vidéo, lien — l'un sous l'autre.
EMPILE = re.compile(
    r"> \[!abstract\] Les faits\n((?:>[^\n]*\n)+)\n"
    r"!\[\[(reels/[^\]|]+)(?:\|\d+)?\]\]\n\n"
    r"(?:\[Voir le post d'origine\]\(([^)]+)\)\n)?"
)


def poser_sources(texte: str, sources: list[tuple[str, str, str]]) -> str:
    """Pose (ou remplace) la section « Sources de presse » juste sous le tableau d'une fiche V3."""
    texte = re.sub(r"^## Sources de presse\n.*?(?=^## |\Z)", "", texte, count=1, flags=re.MULTILINE | re.DOTALL)
    if not sources:
        return texte
    bloc = "\n".join(_liste_sources(sources))
    position = texte.find("\n## ")
    if position == -1:
        return texte.rstrip() + "\n\n" + bloc.rstrip() + "\n"
    return texte[: position + 1] + bloc + "\n" + texte[position + 1 :]


def vers_v3(
    texte: str,
    vault: Path | None = None,
    identifiant: str = "",
    sources: list[tuple[str, str, str]] | None = None,
    phrase: str = "",
) -> str | None:
    """Fiche V2 empilée -> V3 : tout dans un tableau vidéo | faits, plus de « Liens », « Ce que dit le
    reel » ni « Affirmations vérifiables » (rangés dans `.sources/`). None si la fiche n'est pas en V2.

    `sources` : articles de presse qui corroborent le fait ; `phrase` : remplace la phrase des faits.
    """
    m = EMPILE.search(texte)
    entete = re.match(r"^---\r?\n.*?\r?\n---\r?\n", texte, re.DOTALL)
    if not m or not entete:
        return None
    corps = texte[entete.end() :]
    sections = _sections(corps)
    titre = (re.search(r"^# (.+)$", corps, re.MULTILINE) or [None, identifiant])[1]
    faits = phrase or " ".join(re.sub(r"^>\s?", "", ligne) for ligne in m.group(1).splitlines()).strip()
    cat = CATEGORIE.search(sections.get("Liens", ""))

    _ranger(vault, identifiant, "detail", sections.get("Ce que dit le reel", ""))
    _ranger(vault, identifiant, "affirmations", _utile(sections.get("Affirmations vérifiables", "")))

    haut = [f"# {titre}", ""] + bloc_haut(
        faits, m.group(2), m.group(3) or "", lire_frontmatter(texte), cat.group(1) if cat else ""
    )
    bas = _liste_sources(sources or [])
    for nom in ("Texte à l'écran", "Transcript"):
        if sections.get(nom):
            bas += [f"## {nom}", "", sections[nom], ""]
    return entete.group(0).rstrip("\n") + "\n\n" + "\n".join(haut + bas).rstrip() + "\n"


def refondre(texte: str, vault: Path | None = None, identifiant: str = "") -> str | None:
    """Renvoie la fiche au format V3, ou None si elle l'est déjà. Écrit les sources brutes si `vault`."""
    if "[!abstract] En une phrase" not in texte:
        return None
    m = re.match(r"^---\r?\n.*?\r?\n---\r?\n", texte, re.DOTALL)
    if not m:
        return None
    entete, corps = m.group(0).rstrip("\n"), texte[m.end() :]
    fm = lire_frontmatter(texte)
    sections = _sections(corps)

    titre = (re.search(r"^# (.+)$", corps, re.MULTILINE) or [None, identifiant])[1]
    video = re.search(r"^!\[\[(reels/[^\]|]+)(?:\|\d+)?\]\]$", corps, re.MULTILINE)
    url = (re.search(r"\]\((https?://[^)]+)\)", corps) or [None, fm.get("source", "")])[1]
    resume = re.search(r"> \[!abstract\][^\n]*\n((?:>[^\n]*\n?)+)", corps)
    phrase = re.sub(r"^>\s?", "", resume.group(1), flags=re.MULTILINE).strip() if resume else ""

    brut_transcript = _utile(sections.get("Transcript", ""))
    brut_ocr = _utile(sections.get("Texte à l'écran", ""))
    noms = list(fm.get("entites") or [])

    _ranger(vault, identifiant, "transcripts", brut_transcript)
    _ranger(vault, identifiant, "ocr", brut_ocr)
    _ranger(vault, identifiant, "detail", retirer_horodatages(_utile(sections.get("Ce que dit le reel", ""))))
    _ranger(vault, identifiant, "affirmations", _utile(sections.get("Affirmations vérifiables", "")))

    cat = CATEGORIE.search(sections.get("Liens", ""))
    haut = [f"# {titre}", ""] + bloc_haut(
        phrase, video.group(1) if video else "", url, fm, cat.group(1) if cat else ""
    )

    bas: list[str] = []
    transcript = transcript_propre(brut_transcript)
    ocr = ocr_propre(brut_ocr, noms)
    if ocr and not redondant(ocr, transcript):
        bas += ["## Texte à l'écran", "", ocr, ""]
    if transcript:
        bas += ["## Transcript", "", transcript, ""]

    return entete + "\n\n" + "\n".join(haut + bas).rstrip() + "\n"


def main() -> int:
    parseur = argparse.ArgumentParser(prog="reels-refonte", description="Passe les fiches au format V3 (idempotent).")
    parseur.add_argument("--vault", required=True)
    parseur.add_argument("--groupe", default="tous", help="dossier racine à refondre, ou « tous » (défaut)")
    parseur.add_argument("--essai", action="store_true", help="affiche la première fiche sans rien écrire")
    args = parseur.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    vault = Path(args.vault).expanduser()
    fiches = [f for f in lister(vault) if args.groupe == "tous" or f.relative_to(vault).parts[0] == args.groupe]
    faites = 0
    for chemin in fiches:
        texte = chemin.read_text(encoding="utf-8")
        fm = lire_frontmatter(texte)
        if fm.get("statut") == "brut":  # pas encore enrichie : la phrase est un gabarit
            continue
        identifiant = fm.get("id") or chemin.stem
        nouveau = refondre(texte, vault, identifiant) or vers_v3(texte, vault, identifiant)
        if nouveau is None:
            continue
        if args.essai:
            sys.stdout.reconfigure(encoding="utf-8")
            print(nouveau)
            return 0
        chemin.write_text(nouveau, encoding="utf-8")
        faites += 1
    LOGGER.info("%d fiche(s) refondue(s) sur %d.", faites, len(fiches))
    return 0


if __name__ == "__main__":
    sys.exit(main())
