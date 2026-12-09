# Reprendre le projet sur une autre machine

## Ce qui part où

| Quoi | Comment |
|---|---|
| Code, scripts, docs, règles (`CLAUDE.md`) | **Git** : `floSa/Reels-Instagram-Graph-MD` |
| Tout le reste : fiches, vidéos, récolte (`.recolte/`), état, `REPRISE.md` | **Clé USB** : le dossier `Documents\Vault-Reels`, en entier (≈ 5 Go) |

Copier le dossier **avec ses dossiers cachés** (`.recolte`, `.obsidian`).

## Sur la nouvelle machine (Windows + WSL Ubuntu)

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
uv tool install yt-dlp
sudo apt install -y ffmpeg
git clone git@github.com:floSa/Reels-Instagram-Graph-MD.git
cd Reels-Instagram-Graph-MD && uv sync
```

1. Copier `Vault-Reels` de la clé dans `C:\Users\<toi>\Documents\`.
2. Obsidian : *Ouvrir un dossier comme coffre* → `Vault-Reels`.
3. Claude Code dans le dépôt : « Le vault est dans
   `/mnt/c/Users/<toi>/Documents/Vault-Reels`. Lis son REPRISE.md et le
   CLAUDE.md du dépôt, puis reprends. »

## OCR sur la carte NVIDIA (première tâche restante)

```bash
uv sync --extra ocr
uv pip uninstall onnxruntime
uv pip install "onnxruntime-gpu[cuda,cudnn]"
REELS_OCR_GPU=1 uv run --no-sync reels-ocr --vault /mnt/c/Users/<toi>/Documents/Vault-Reels --processus 2
```

Non testé (pas de carte NVIDIA sur l'ancien PC). Prérequis : pilote NVIDIA
Windows récent. Si le GPU n'est pas pris, la même commande sans
`REELS_OCR_GPU=1` tourne sur le processeur (~40 s par reel). Les reels déjà
passés sont sautés.

## Ensuite : réenrichir avec le texte à l'écran

```bash
uv run python scripts/enrichissement/extraire.py /mnt/c/Users/<toi>/Documents/Vault-Reels paquets 25 --tout
# un lot par paquet, rédigé par des sous-agents selon scripts/enrichissement/consignes.md → lots/lot_NN.json
bash scripts/enrichissement/appliquer.sh /mnt/c/Users/<toi>/Documents/Vault-Reels lots
```

## Pour télécharger de nouveaux reels (plus tard)

- Firefox connecté à Instagram et Facebook (cookies de la récolte).
- Serveur Whisper local et scripts du skill `watch` : variable
  `REELS_GRAPH_MD_WATCH_SCRIPTS` vers `…/skills/externes/watch/scripts`.
- `uv run reels-urls --dossier <vault>/.recolte`, puis
  `uv run reels-sync --vault <vault> --cookies firefox`.
