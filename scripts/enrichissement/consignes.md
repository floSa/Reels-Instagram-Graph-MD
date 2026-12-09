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
- **phrase** : LE fait en une phrase : qui a dit ou fait quoi, où, quand si
  connu, avec la citation exacte entre « » quand il y en a une.
- **themes** : le PREMIER élément est la catégorie, OBLIGATOIREMENT une de :
  `propos de politiques` (ce qu'un politique a dit ou fait),
  `violences policières`, `racisme et discriminations`, `extrême droite`,
  `justice et libertés`, `économie et social`, `médias et désinformation`,
  `mobilisations`, `international`, `hors sujet`, `non exploitable`.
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
