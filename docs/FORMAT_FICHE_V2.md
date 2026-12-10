# Format cible des fiches (V2) — Consignes pour la prochaine étape

Objectif : **une fiche lisible d'un seul coup d'œil**, sans scroll infini, centrée uniquement sur les faits directs.

## 1. Contenu & rédaction (règles strictes)

- **Zéro présentateur / random** : ne **jamais** citer la personne qui partage, commente ou présente la vidéo (ex. jamais « Dari dénonce… »). Ne nommer une personne que s'il s'agit d'un responsable politique, d'une personnalité publique ou d'un acteur direct des faits.
- **Titre court et impactant** : thématique + fait direct (ex. `Deux poids deux mesures, tireur raciste à Trappes`). Pas de commentaire inutile, pas de nom de créateur.
- **Fidélité au titre de la vidéo** : si la vidéo affiche son propre titre ou intitulé (graphique, bandeau, carton d'ouverture), le titre de la fiche le reprend tel quel, sans reformulation « neutre » : on garde les mots qui portent le sens (ex. « Élysée 2022 : la bulle Zemmour », pas « Zemmour en tête de la médiatisation »). Aucun euphémisme, aucun adoucissement, aucun rééquilibrage : la fiche rapporte ce que la source dit, attribué à son auteur.
- **Faits directs uniquement** : ce qui se passe dans la scène, la thématique, la déclaration choquante, le mensonge, la contradiction, la violence.

## 2. Structure et mise en page d'une fiche (dans cet ordre)

1. **L'information clé en premier** : résumé court et précis des faits directs, visible immédiatement sans scroller.
2. **La vidéo en format compact** : taille fixée (ex. `![[reels/xxx.mp4|320]]` ou CSS Obsidian) pour ne pas occuper toute la page, tout en restant cliquable en plein écran.
3. **Sources médias (étape dédiée)** : liens vers des articles de presse (Le Monde, Mediapart, Rue89, AFP, etc.) quand les faits sont couverts. Lister à part les reels impossibles à sourcer automatiquement pour annotation/description manuelle par l'utilisateur.
4. **Texte à l'écran (OCR) nettoyé** : texte couplé en phrases propres et concises (pas de saut de ligne tous les 3 mots, pas de TOUT MAJUSCULES, pas de pavé de 20 lignes).
5. **Transcript propre sans horodatage** : bloc de texte fluide et lisible (la version horodatée peut être stockée à part ou repliée si besoin).
6. **Pas de légende du post** dans la fiche (supprimée de l'affichage).

## 3. État d'avancement (10 décembre 2026)

| Point | État |
|---|---|
| Mise en page V2 des 439 fiches `Politique/` (`uv run reels-refonte --vault <vault> --groupe Politique`) | Fait |
| Sauvegarde d'avant refonte | `C:\Users\FLORIAN\Documents\_Sauvegardes\Vault-Reels-avant-V2` |
| Versions brutes (transcript horodaté, OCR en lignes) | `<vault>/.sources/transcripts` et `.sources/ocr` |
| OCR doublon des sous-titres | Section supprimée si elle répète le transcript ; sinon paragraphe de 800 caractères max |
| Titres courts, sans présentateur | Fait (439) |
| `propos de politiques` éclaté | Fait : Scandales et mensonges, Élections et partis, Gouvernement et Parlement |
| Mise en page V3 (tableau vidéo \| faits + catégorie + lien + infos ; plus de « Liens », « Ce que dit le reel », « Affirmations vérifiables », rangés dans `.sources/`) | Fait sur `Politique/` (439) |
| Sources de presse (section sous le tableau, `scripts/enrichissement/poser_sources.py`) | 141 fiches sur 439. Uniquement Politique, pas pour les vidéos de citoyens, sketchs ou opinions. Le moteur de recherche de l'assistant est bloqué sur Le Monde, Libération, Le Figaro, Le Parisien et franceinfo : la troisième passe passe par Google Actualités (flux RSS), dont les liens sont des redirections Google qui ouvrent l'article. Titres et rapprochements non relus |
| Phrase « Les faits » (le fait en premier, comme la fiche AfD) | Réécrite sur les 439 fiches Politique par sous-agents, à partir du transcript et de l'OCR. Non relue une à une : une dizaine de fiches au fait peu précis (musique, légende vide) ne sont que reformulées |
| Autres dossiers (Culture & Médias, Divers, Humour, Jeux, Sport, Tech & IA) | Passés en V3 le 10 décembre (281 fiches, sans sources de presse : uniquement Politique). `reels-refonte` convertit désormais tous les dossiers et ignore les fiches `brut` ; `appliquer.sh` l'appelle |
| Fiches « à vérifier » | 45 relues avec 6 images par vidéo (`scripts/enrichissement/retitrer.py`) : nouveaux titres et phrases, 1 reste à vérifier. Images non toutes examinées par les agents (3 à 5 sur 6) ; certains détails (œuvre jouée, personne) volontairement non nommés quand rien ne les prouve |
| Fidélité des titres Politique (le titre de la vidéo est repris tel quel) | Relecture des 439 fiches par 8 agents le 10 décembre : 120 titres/phrases corrigés (titre affiché à l'écran repris, adoucissements retirés). 15 corrections refusées car elles ajoutaient le nom du compte ou du présentateur, 7 refusées à la main car elles retiraient un nom présent dans la vidéo. Les agents ne voyaient que les 700 premiers caractères de l'OCR et du transcript : relire à la main les fiches sensibles |

Attention : `reels-mailler` travaille sur tout le vault et crée des sous-dossiers de thème dans les dossiers plats (Humour, Sport…). Ne le lancer qu'après avoir vérifié, ou remettre les dossiers à plat ensuite.

## 4. Organisation & graphe

- **1 reel = 1 seule catégorie** (jamais de lien croisé entre deux catégories ; les thèmes secondaires restent en tags uniquement).
- **Couleurs du graphe par nuances** : foncé (grande thématique) → moyen (sous-thématiques) → clair (reels).
- **Sous-thématiques Politique** : remplacer `propos de politiques` par des sous-thématiques parlantes avant de finaliser `Politique/`.
