"""Tests des fonctions pures d'écriture de fiche et de maillage."""

from reels_graph_md import fiche, mailler


class TestYamlSur:
    def test_echappe_les_guillemets_et_deux_points(self):
        # Une légende de reel réelle : `:` et `"` cassent un frontmatter non quoté
        # et Obsidian n'affiche alors aucune propriété, en silence.
        assert fiche._yaml('Titre : "le vrai" chiffre') == '"Titre : \\"le vrai\\" chiffre"'

    def test_aplatit_les_retours_ligne(self):
        assert "\n" not in fiche._yaml("ligne1\nligne2")

    def test_liste(self):
        assert fiche._yaml(["a", "b"]) == '["a", "b"]'

    def test_vide(self):
        assert fiche._yaml("") == '""'
        assert fiche._yaml(None) == '""'


class TestFiabilite:
    def test_haute_avec_un_vrai_transcript(self):
        assert fiche.evaluer_fiabilite(" ".join(["mot"] * 30), "") == "haute"

    def test_moyenne_sur_un_transcript_court(self):
        assert fiche.evaluer_fiabilite("un deux trois quatre cinq six", "") == "moyenne"

    def test_legende_seule_sans_audio(self):
        assert fiche.evaluer_fiabilite("", "une légende assez longue pour compter") == "legende_seule"

    def test_vide_quand_il_n_y_a_rien(self):
        assert fiche.evaluer_fiabilite("", "") == "vide"


class TestConstruction:
    def _fiche(self, **kw):
        defauts = dict(
            identifiant="insta_ABC",
            url="https://instagram.com/reel/ABC",
            plateforme="instagram",
            meta={"title": "Un titre", "uploader": "compte", "duration": 42,
                  "description": "légende : avec un deux-points",
                  "upload_date": "20260314"},
            transcript="[00:00] bonjour",
        )
        defauts.update(kw)
        return fiche.construire(**defauts)

    def test_frontmatter_parsable(self):
        entete = mailler.lire_frontmatter(self._fiche())
        assert entete["plateforme"] == "instagram"
        assert entete["auteur"] == "compte"
        assert entete["themes"] == []

    def test_convertit_la_date_yyyymmdd(self):
        assert mailler.lire_frontmatter(self._fiche())["date_publication"] == "2026-03-14"

    def test_embarque_la_video(self):
        rendu = self._fiche(chemin_video="reels/insta_ABC.mp4")
        assert "![[reels/insta_ABC.mp4]]" in rendu

    def test_legende_verbatim(self):
        assert "légende : avec un deux-points" in self._fiche()

    def test_signale_l_absence_d_audio(self):
        assert "(pas d'audio exploitable)" in self._fiche(transcript="")

    def test_section_captions_seulement_si_presente(self):
        assert "sous-titres de la plateforme" not in self._fiche()
        assert "sous-titres de la plateforme" in self._fiche(transcript_captions="[00:01] x")


class TestFrontmatter:
    def test_liste_avec_virgule_dans_un_element(self):
        texte = '---\nentites: ["Loi de finances, 2026", "Assemblée"]\n---\n'
        assert mailler.lire_frontmatter(texte)["entites"] == ["Loi de finances, 2026", "Assemblée"]

    def test_sans_frontmatter(self):
        assert mailler.lire_frontmatter("# Titre seul\n") == {}


class TestNomDeNote:
    def test_neutralise_les_caracteres_interdits(self):
        assert "/" not in mailler.nom_de_note("Budget 2026 / PLF")
        assert ":" not in mailler.nom_de_note("Loi : finances")


class TestMaillage:
    def _vault(self, tmp_path, themes, entites):
        dossier = tmp_path / "fiches"
        dossier.mkdir()
        (dossier / "insta_A.md").write_text(
            f"---\nthemes: {themes}\nentites: {entites}\n---\n\n# Le titre A\n",
            encoding="utf-8",
        )
        return tmp_path, dossier

    def test_pose_les_liens(self, tmp_path):
        vault, dossier = self._vault(tmp_path, '["politique"]', '["Assemblée nationale"]')
        f = mailler.collecter(dossier)[0]
        assert mailler.poser_liens(f) is True
        texte = f["chemin"].read_text(encoding="utf-8")
        assert "[[politique]]" in texte
        # Pas de page par entité : seul le thème regroupe.
        assert "[[Assemblée nationale]]" not in texte

    def test_idempotent(self, tmp_path):
        vault, dossier = self._vault(tmp_path, '["politique"]', "[]")
        f = mailler.collecter(dossier)[0]
        assert mailler.poser_liens(f) is True
        # Deuxième passe : rien à changer, et surtout pas de section empilée
        assert mailler.poser_liens(f) is False
        assert f["chemin"].read_text(encoding="utf-8").count(mailler.MARQUEUR) == 1

    def test_liens_sous_le_resume_meme_s_ils_etaient_en_fin(self, tmp_path):
        vault, dossier = self._vault(tmp_path, '["politique"]', "[]")
        chemin = dossier / "insta_A.md"
        chemin.write_text(chemin.read_text(encoding="utf-8")
                          + "\n## Ce que dit le reel\n\nx\n\n## Liens\n\nThèmes : [[vieux]]\n", encoding="utf-8")
        f = mailler.collecter(dossier)[0]
        assert mailler.poser_liens(f) is True
        texte = chemin.read_text(encoding="utf-8")
        assert texte.index(mailler.MARQUEUR) < texte.index("## Ce que dit le reel")
        assert "[[vieux]]" not in texte and texte.count(mailler.MARQUEUR) == 1
        assert mailler.poser_liens(mailler.collecter(dossier)[0]) is False

    def test_ignore_une_fiche_non_enrichie(self, tmp_path):
        vault, dossier = self._vault(tmp_path, "[]", "[]")
        assert mailler.poser_liens(mailler.collecter(dossier)[0]) is False

    def test_note_index_liste_les_reels(self, tmp_path):
        vault, dossier = self._vault(tmp_path, '["politique"]', "[]")
        fiches = mailler.collecter(dossier)
        chemin = mailler.ecrire_note_index(vault / "themes", "politique", fiches, "theme")
        assert "[[insta_A|Le titre A]]" in chemin.read_text(encoding="utf-8")


class TestRangement:
    def _fiche(self, tmp_path):
        dossier = tmp_path / "fiches"
        dossier.mkdir()
        chemin = dossier / "insta_A.md"
        chemin.write_text('---\nid: "insta_A"\nsource: "u"\nthemes: ["violences policières", "justice"]\n---\n\n'
                          "# Gor relaxé grâce aux vidéos\n", encoding="utf-8")
        return chemin

    def test_range_dans_le_dossier_du_theme_principal_sous_son_titre(self, tmp_path):
        rangee = fiche.ranger(tmp_path, self._fiche(tmp_path))
        assert rangee == tmp_path / "violences policières" / "Gor relaxé grâce aux vidéos.md"
        assert fiche.trouver(tmp_path, "insta_A") == rangee
        assert fiche.lister(tmp_path) == [rangee]

    def test_mailler_pose_une_page_de_liens_par_dossier_de_theme(self, tmp_path):
        fiche.ranger(tmp_path, self._fiche(tmp_path))
        mailler.mailler(tmp_path)
        page = tmp_path / "violences policières" / "violences policières.md"
        assert "[[Gor relaxé grâce aux vidéos|Gor relaxé grâce aux vidéos]]" in page.read_text(encoding="utf-8")
        # Thème secondaire : pas de dossier, pas de page, pas de lien mort — il reste en tag.
        assert not (tmp_path / "justice").exists()
        assert "[[justice]]" not in fiche.lister(tmp_path)[0].read_text(encoding="utf-8")
        assert fiche.lister(tmp_path) == [tmp_path / "violences policières" / "Gor relaxé grâce aux vidéos.md"]

    def test_hors_collection_sort_du_dossier_du_groupe(self, tmp_path):
        chemin = self._fiche(tmp_path)
        texte = chemin.read_text(encoding="utf-8").replace('themes: ["violences policières", "justice"]',
                                                          'groupes: ["Politique"]\nthemes: ["hors collection", "sport"]')
        chemin.write_text(texte, encoding="utf-8")
        rangee = fiche.ranger(tmp_path, chemin)
        assert rangee == tmp_path / "Hors Politique" / "Gor relaxé grâce aux vidéos.md"
        mailler.mailler(tmp_path)
        assert "[[Gor relaxé" in (tmp_path / "Hors Politique" / "Hors Politique.md").read_text(encoding="utf-8")
        assert not (tmp_path / "Politique").exists()  # rien d'autre dans la collection : pas de page Politique
        assert "[[hors collection]]" not in rangee.read_text(encoding="utf-8")

    def test_groupe_au_dessus_des_themes(self, tmp_path):
        chemin = self._fiche(tmp_path)
        chemin.write_text(chemin.read_text(encoding="utf-8").replace("themes:", 'groupes: ["Politique"]\nthemes:'),
                          encoding="utf-8")
        rangee = fiche.ranger(tmp_path, chemin)
        assert rangee == tmp_path / "Politique" / "violences policières" / "Gor relaxé grâce aux vidéos.md"
        mailler.mailler(tmp_path)
        assert (tmp_path / "Politique" / "violences policières" / "violences policières.md").exists()
        groupe = (tmp_path / "Politique" / "Politique.md").read_text(encoding="utf-8")
        assert "[[violences policières|violences policières]] (1)" in groupe and "justice" not in groupe
        assert fiche.lister(tmp_path) == [rangee]


class TestDuree:
    def test_arrondie_a_la_seconde(self):
        # yt-dlp rend un flottant : 62.367000579833984 dans un frontmatter est
        # illisible et sans intérêt à la milliseconde près.
        rendu = fiche.construire(
            identifiant="x", url="https://instagram.com/reel/X", plateforme="instagram",
            meta={"duration": 62.367000579833984}, transcript="",
        )
        assert mailler.lire_frontmatter(rendu)["duree_s"] == "62"

    def test_duree_absente(self):
        rendu = fiche.construire(
            identifiant="x", url="https://instagram.com/reel/X", plateforme="instagram",
            meta={}, transcript="",
        )
        assert mailler.lire_frontmatter(rendu)["duree_s"] == ""
