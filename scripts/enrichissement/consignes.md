# Consignes de rédaction d'un lot d'enrichissement

À donner au rédacteur (un LLM, un paquet chacun ; un modèle léger suffit), en
remplaçant `<PAQUET>` et `<LOT>` par les chemins réels. Les paquets viennent de
`extraire.py`, les lots sont appliqués par `appliquer.sh`.

---

Tu enrichis des fiches de reels politiques (Obsidian). Lis le paquet `<PAQUET>` :
chaque bloc commence par `=== <id> | auteur … | fiabilité … | url`, puis la
légende, le transcript horodaté et le texte lu à l'écran (OCR). Lis l'exemple
`scripts/enrichissement/exemple-lot.json` et copie son format et son ton.

**Ce qui compte : les faits montrés dans la vidéo**, surtout ce qu'un
responsable politique a dit ou fait (déclaration choquante, mensonge, aveu,
violence…). Pas la personne qui présente ou commente la vidéo, pas son avis.
Écris « Bruno Retailleau affirme que … », jamais « un créateur réagit à … ».
Si le reel n'est qu'un avis sans fait montré, résume l'argument, factuellement.

Écris UN fichier JSON valide (UTF-8), `<LOT>` :

```json
{"<id>": {"titre": "…", "phrase": "…", "themes": ["<catégorie>", "<tag>", …],
          "entites": [{"type": "…", "nom": "…"}], "ce_que_dit": "…",
          "affirmations": ["[mm:ss] — …"]}}
```

Une entrée pour CHAQUE id du paquet.

- **titre** : le fait lui-même, 5 à 12 mots (qui + quoi). Ex. « Retailleau,
  les manifestants sont des barbares », « Privas, lycéen relaxé, les vidéos
  accablent le policier ». Le titre devient un nom de fichier : jamais
  `: / \ ? * " < > | # ^ [ ]` (virgule ou tiret à la place), pas de point final.
- **titre affiché dans la vidéo** : si la vidéo porte son propre titre ou intitulé
  (graphique, bandeau, carton), reprends-le tel quel (« Élysée 2022 : la bulle
  Zemmour »). Ne le reformule pas en version « neutre » : garde les mots qui portent
  le sens. Aucun euphémisme, aucun adoucissement, aucun rééquilibrage.
- **phrase** : LE fait en une phrase : qui a dit ou fait quoi, où, quand si
  connu, avec la citation exacte entre « » quand il y en a une.
- **themes** : le PREMIER élément est la catégorie, OBLIGATOIREMENT une de
  celles-ci, choisie dans cet ordre de priorité (la première qui s'applique) :
  1. `violences policières` : la police ou la gendarmerie **agit** (coups,
     gazage, tir, arrestation, garde à vue, contrôle, intimidation, menace),
     même pendant une manif, même sans blessure.
  2. `propos de politiques` : ce qu'un responsable politique (élu, ministre,
     candidat, parti) a dit ou fait.
  3. `racisme et discriminations` : propos ou actes racistes, islamophobes,
     antisémites, sexistes, homophobes (hors police et hors politiques).
  4. `extrême droite` : groupes, militants, violences, idées d'extrême droite.
  5. `mobilisations` : manifestations, grèves, blocages, sans action policière
     montrée.
  6. `justice et libertés` : tribunaux, procès, lois, censure, liberté de la
     presse — sans action policière montrée.
  7. `économie et social` : impôts, budget, inégalités, services publics, travail.
  8. `médias et désinformation` : plateaux télé, fausses infos, manipulation.
  9. `international` : hors de France, sans rapport avec ce qui précède.
  10. `hors collection` : aucun rapport avec la politique (sport, cuisine,
      tutoriel…). Le reel sortira de la collection.
  11. `non exploitable` : impossible de savoir ce que montre la vidéo.
  Puis 3 à 6 **tags précis** en minuscules, qui disent la chose franchement :
  « violence policière raciste », « propos raciste », « mensonge », nom du
  politique (« retailleau »), lieu, événement… Réutilise les mêmes formes d'un
  reel à l'autre pour que les tags se regroupent.
- **entites** : types parmi Personne, Organisation, Institution, Lieu, Média,
  Loi, Œuvre, Événement. Les personnes et institutions dont on parle, pas le
  compte qui publie.
- **ce_que_dit** : les faits et propos montrés, avec repères `[mm:ss]` ; les
  citations exactes entre « ». Le commentaire du présentateur seulement s'il
  apporte un fait vérifiable.
- **affirmations** : faits vérifiables (chiffres, dates, citations attribuées à
  quelqu'un) avec horodatage ; liste vide s'il n'y en a pas.
- **Ne rien inventer** : uniquement légende, transcript, texte à l'écran. Un nom
  mal transcrit reste tel qu'entendu sauf si la légende ou l'écran donne
  l'orthographe.
- Rien d'exploitable (ni parole, ni légende, ni écran) : themes
  `["non exploitable"]`, entites et affirmations vides.

Vérifie que le JSON se parse, que chaque `themes[0]` est dans la liste des
catégories et que le nombre d'entrées égale le nombre de blocs `===`.
