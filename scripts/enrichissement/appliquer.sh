#!/usr/bin/env bash
# Applique les lots JSON rédigés (lot_*.json), passe les fiches en V3, range, régénère liens et index.
#   bash scripts/enrichissement/appliquer.sh <vault> <dossier_lots>
# Un lot accepté est renommé .fait ; un lot refusé reste en place, avec la raison affichée.
set -o pipefail
cd "$(dirname "$0")/../.."
V="$1"; L="$2"
for lot in "$L"/lot_*.json; do
  [ -e "$lot" ] || continue
  echo "== $(basename "$lot")"
  uv run reels-enrichir --vault "$V" --depuis "$lot" 2>&1 | grep -v "^Lance" | head -4 && mv "$lot" "$lot.fait"
done
uv run reels-refonte --vault "$V" 2>&1 | tail -1
uv run reels-mailler --vault "$V" 2>&1 | tail -2
uv run python -c "from reels_graph_md import index; from pathlib import Path; index.construire_index(Path('$V'))"
echo "brut restant : $(grep -l '^statut: brut' "$V"/fiches/*.md 2>/dev/null | wc -l)"
