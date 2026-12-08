"""Tests de la mise en forme du texte lu à l'écran (sans moteur OCR)."""

from reels_graph_md import ocr


def test_dedoublonne_les_lectures_successives():
    lues = ["ycéen accusé de violences", "un lycéen accusé de violences", "DR", "le 2 décembre 2026.",
            "le 2 décembre 2026."]
    assert ocr.dedoublonner(lues) == ["un lycéen accusé de violences", "le 2 décembre 2026."]


def test_section_avant_la_legende_et_idempotente():
    fiche = "# T\n\n## Ce que dit le reel\n\nx\n\n## Légende du post\n\nlég\n\n## Transcript\n\n[00:00] a\n"
    une = ocr.poser_section(fiche, ["PRIVAS, ARDÈCHE"])
    assert une.index(ocr.TITRE) < une.index("## Légende du post")
    assert "PRIVAS, ARDÈCHE" in une
    deux = ocr.poser_section(une, [])
    assert deux.count(ocr.TITRE) == 1 and ocr.AUCUN in deux and "PRIVAS" not in deux
