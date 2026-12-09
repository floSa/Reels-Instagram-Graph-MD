# Reprendre le projet sur une autre machine

## Ce qui part où

| Quoi | Comment | Où sur l'ancien PC |
|---|---|---|
| Code, scripts, docs | **Git** (déjà poussé) | `~/Projets/Autres-Projets/Reels-Instagram-Graph-MD` |
| Le vault (fiches, vidéos ~5 Go, journal) | **Clé USB** | `C:\Users\<toi>\Documents\Vault-Reels` |
| La récolte (liste des enregistrés, noms des collections) | **Clé USB** | `C:\Users\<toi>\Documents\Enregistres-Reels` |

Copier les deux dossiers **en entier**. Sans la récolte, la synchro ne sait plus
quels reels font partie de « Politique ».

## Sur la nouvelle machine (Windows + WSL Ubuntu)

```bash
# 1. outils
curl -LsSf https://astral.sh/uv/install.sh | sh
uv tool install yt-dlp
sudo apt install -y ffmpeg

# 2. code
git clone git@github.com:floSa/Reels-Instagram-Graph-MD.git
cd Reels-Instagram-Graph-MD && uv sync
```

3. Copier les deux dossiers de la clé dans `C:\Users\<toi>\Documents\`.
4. Dans `Vault-Reels/theme.json`, corriger le chemin `recolte`
   (`/mnt/c/Users/<toi>/Documents/Enregistres-Reels`).
5. Obsidian : *Ouvrir un dossier comme coffre* → `Vault-Reels`.

## OCR sur la carte NVIDIA (texte à l'écran)

Reprend là où il s'est arrêté : les fiches qui ont déjà leur section « Texte à
l'écran » sont sautées.

```bash
uv sync --extra ocr
uv pip uninstall onnxruntime
uv pip install "onnxruntime-gpu[cuda,cudnn]"
REELS_OCR_GPU=1 uv run --no-sync reels-ocr --vault /mnt/c/Users/<toi>/Documents/Vault-Reels --processus 2
```

Non testé : l'ancien PC n'a pas de carte NVIDIA. Prérequis : pilote NVIDIA
Windows récent (CUDA passe dans WSL). Si le GPU n'est pas pris, la même commande
sans `REELS_OCR_GPU=1` tourne sur le processeur, plus lentement (~40 s par reel).

## Après l'OCR : réenrichir avec le texte à l'écran

```bash
uv run python scripts/enrichissement/extraire.py /mnt/c/Users/<toi>/Documents/Vault-Reels paquets 25 --tout
```

Puis, dans Claude Code : « rédige un lot par paquet selon
`scripts/enrichissement/consignes.md`, avec des sous-agents Sonnet, sortie
`lots/lot_NN.json` ». Enfin :

```bash
bash scripts/enrichissement/appliquer.sh /mnt/c/Users/<toi>/Documents/Vault-Reels lots
```

## Pour télécharger de nouveaux reels (plus tard)

- Firefox connecté à Instagram et Facebook (les cookies servent à la récolte).
- Serveur Whisper local et scripts du skill `watch` : variable
  `REELS_GRAPH_MD_WATCH_SCRIPTS` vers `…/skills/externes/watch/scripts`.
- Puis `uv run reels-urls` (récolte) et `uv run reels-sync --vault … --cookies firefox`.
