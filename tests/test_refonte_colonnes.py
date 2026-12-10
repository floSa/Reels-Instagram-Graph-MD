from reels_graph_md import mailler
from reels_graph_md.refonte import poser_sources, vers_v3

V2 = """---
id: "x"
plateforme: "instagram"
date_publication: "2026-09-08"
duree_s: 75
themes: ["afd", "allemagne"]
---

# Titre

> [!abstract] Les faits
> Une phrase | avec une barre.

![[reels/x.mp4|420]]

[Voir le post d'origine](https://instagram.com/reel/x)

## Liens

Catégorie : [[afd]]

## Ce que dit le reel

Détail redondant.

## Affirmations vérifiables

- une affirmation

## Texte à l'écran

Texte lu.

## Transcript

Paroles.
"""


def test_v3_met_tout_dans_le_tableau_et_retire_les_sections_redondantes(tmp_path):
    sortie = vers_v3(V2, tmp_path, "x", sources=[("Un article", "Correctiv", "https://c.org/a")])
    assert "| ![[reels/x.mp4]] | **Les faits**<br>Une phrase \\| avec une barre.<br><br>Catégorie : [[afd]]<br>" in sortie
    assert "[instagram.com/reel/x](https://instagram.com/reel/x)<br>2026-09-08 · 1 min 15 s · instagram<br>**Thèmes** : afd, allemagne |" in sortie
    assert "- [Un article](https://c.org/a) — Correctiv" in sortie
    for disparu in ("[!abstract]", "## Liens", "## Ce que dit le reel", "## Affirmations vérifiables"):
        assert disparu not in sortie
    assert "## Texte à l'écran" in sortie and "## Transcript" in sortie
    # Rien n'est perdu : le détail et les affirmations sont rangés à part.
    assert (tmp_path / ".sources" / "detail" / "x.txt").read_text(encoding="utf-8").strip() == "Détail redondant."
    assert "une affirmation" in (tmp_path / ".sources" / "affirmations" / "x.txt").read_text(encoding="utf-8")


def test_v3_est_idempotent():
    assert vers_v3(vers_v3(V2), None) is None


def test_mailler_met_a_jour_la_categorie_dans_le_tableau(tmp_path):
    chemin = tmp_path / "x.md"
    chemin.write_text(vers_v3(V2), encoding="utf-8")
    fiche = mailler.collecter([chemin])[0]
    fiche["themes"] = ["extrême droite"]
    assert mailler.poser_liens(fiche) is True
    texte = chemin.read_text(encoding="utf-8")
    assert "Catégorie : [[extrême droite]]" in texte and "[[afd]]" not in texte
    assert "## Liens" not in texte
    assert mailler.poser_liens(fiche) is False


def test_poser_sources_est_idempotent_et_remplace():
    v3 = vers_v3(V2)
    un = poser_sources(v3, [("A", "Le Monde", "https://a.fr/1")])
    assert un.index("## Sources de presse") < un.index("## Texte à l'écran")
    assert poser_sources(un, [("A", "Le Monde", "https://a.fr/1")]) == un
    deux = poser_sources(un, [("B", "AFP", "https://b.fr/2")])
    assert "a.fr" not in deux and "b.fr" in deux
    assert poser_sources(un, []) == v3


V1 = """---
id: "y"
plateforme: "instagram"
statut: enrichi
themes: ["humour"]
---

# Une blague

![[reels/y.mp4]]

> [!info] [Voir le post d'origine](https://instagram.com/reel/y) — Quelqu'un

> [!abstract] En une phrase
> Une chute.

## Liens

Catégorie : [[Humour]]

## Légende du post

Ouais ?

## Transcript

[00:00] Denis ? Ouais.
"""


def test_v1_vers_v3_garde_la_categorie_et_l_index_lit_la_phrase(tmp_path):
    from reels_graph_md import index
    from reels_graph_md.refonte import refondre

    sortie = refondre(V1, tmp_path, "y")
    assert "Catégorie : [[Humour]]" in sortie and "## Liens" not in sortie and "Légende" not in sortie
    assert index._phrase(sortie) == "Une chute."
    assert refondre(sortie) is None
