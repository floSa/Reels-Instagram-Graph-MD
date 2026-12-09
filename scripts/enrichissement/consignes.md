# Consignes de rédaction d'un lot d'enrichissement

À donner telles quelles au rédacteur (un LLM, un paquet chacun), en remplaçant
`<PAQUET>` et `<LOT>` par les chemins réels. Les paquets viennent de
`extraire.py`, les lots sont appliqués par `appliquer.sh`.

---

Tu enrichis des fiches de reels (Obsidian). Lis le paquet `<PAQUET>` : chaque
bloc commence par `=== <id> | auteur … | fiabilité … | url`, puis la légende, le
transcript horodaté et le texte lu à l'écran (OCR). Lis aussi l'exemple
`scripts/enrichissement/exemple-lot.json` et copie son format et son ton.

Écris UN fichier JSON valide (UTF-8), `<LOT>`, de forme :

```json
{"<id>": {"titre": "…", "phrase": "…", "themes": […], "entites": [{"type": "…", "nom": "…"}],
          "ce_que_dit": "…", "affirmations": ["[mm:ss] — …"]}}
```

Une entrée pour CHAQUE id du paquet, sans en oublier.

- **titre** : 4 à 9 mots, factuel et parlant (qui + quoi), sans point final ni
  `: / \ ? * " < > | # ^ [ ]` (il devient le nom du fichier). Ex. « Gor, lycéen
  relaxé grâce aux vidéos de ses camarades ».
- **phrase** : une phrase qui résume le reel.
- **themes** : 2 à 4 thèmes en minuscules ; **le premier est le thème principal**
  et décide du dossier où la fiche est rangée. Utilise en priorité ces formes
  exactes : violences policières, maintien de l'ordre, police, justice,
  répression, droit de filmer, extrême droite, gauche, racisme, islamophobie,
  antisémitisme, immigration, laïcité, médias, liberté de la presse,
  désinformation, mobilisation sociale, services publics, santé publique,
  éducation, économie, fiscalité, inégalités, travail, féminisme, écologie,
  histoire, international, élections, présidentielle 2027, humour, hors sujet,
  non exploitable. N'en crée un nouveau que si aucun ne convient.
- **entites** : types parmi Personne, Organisation, Institution, Lieu, Média,
  Loi, Œuvre, Événement.
- **ce_que_dit** : un paragraphe factuel avec des repères `[mm:ss]` tirés du
  transcript.
- **affirmations** : faits vérifiables (chiffres, dates, citations attribuées)
  avec leur horodatage ; liste vide s'il n'y en a pas.
- **Ne rien inventer** : uniquement ce qui est dans la légende, le transcript ou
  le texte à l'écran. Un nom mal transcrit reste tel qu'entendu, sauf si la
  légende ou l'écran donne l'orthographe.
- Ni parole, ni légende, ni texte à l'écran exploitables : themes
  `["non exploitable"]`, entites et affirmations vides. Exploitable mais sans
  rapport avec la collection : thème « hors sujet ».
- Fiabilité `legende_seule` : base-toi sur la légende et l'écran, sans
  horodatage inventé.

Vérifie que le JSON se parse et que le nombre d'entrées égale le nombre de blocs
`===` du paquet.
