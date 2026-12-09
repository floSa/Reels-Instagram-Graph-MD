"""Texte incrusté dans les vidéos (OCR), ajouté aux fiches.

    uv run --extra ocr reels-ocr --vault ~/Vault [--intervalle 0.5] [--processus 4]

Beaucoup de reels portent l'information à l'écran — sous-titres incrustés,
cartons, chiffres — et rien à l'oral : sans OCR, leur fiche reste vide et la
recherche ne les trouve pas. Une image toutes les `intervalle` secondes, OCR
local (RapidOCR, PP-OCRv6, couvre le français), lignes dédoublonnées, section
`## Texte à l'écran` dans la fiche. Les fiches qui l'ont déjà sont sautées :
on peut interrompre et relancer.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from difflib import SequenceMatcher
from pathlib import Path

from .fiche import lister

TITRE = "## Texte à l'écran"
AUCUN = "*(aucun texte à l'écran)*"
SCORE_MIN = 0.8
_moteur = None


def dedoublonner(lignes: list[str]) -> list[str]:
    """Une même incrustation lue sur 10 images, parfois tronquée : on garde la version la plus longue."""
    gardees: list[str] = []
    for ligne in lignes:
        ligne = " ".join(ligne.split())
        if len(ligne) < 3 or not re.search(r"\w\w", ligne):
            continue
        cle = ligne.lower()
        for i, g in enumerate(gardees):
            if cle in g.lower() or SequenceMatcher(None, cle, g.lower()).ratio() >= 0.75:
                if len(ligne) > len(g):
                    gardees[i] = ligne
                break
        else:
            gardees.append(ligne)
    return gardees


def poser_section(texte: str, lignes: list[str]) -> str:
    """Écrit (ou remplace) la section, juste avant la légende du post."""
    corps = "\n".join(lignes) if lignes else AUCUN
    bloc = f"{TITRE}\n\n{corps}\n\n"
    texte = re.sub(rf"^{re.escape(TITRE)}\n.*?(?=^## |\Z)", "", texte, count=1, flags=re.MULTILINE | re.DOTALL)
    position = texte.find("\n## Légende du post")
    if position == -1:
        return texte.rstrip() + "\n\n" + bloc
    return texte[: position + 1] + bloc + texte[position + 1 :]


def _ocr_video(video: str, intervalle: float, fils: int) -> list[str]:
    global _moteur
    if _moteur is None:
        use_cuda = os.environ.get("REELS_OCR_GPU") == "1"
        if use_cuda:
            import onnxruntime as ort

            if hasattr(ort, "preload_dlls"):
                ort.preload_dlls()
        from rapidocr import RapidOCR

        _moteur = RapidOCR(params={
            "EngineConfig.onnxruntime.intra_op_num_threads": fils,
            "EngineConfig.onnxruntime.inter_op_num_threads": 1,
            # PC NVIDIA (onnxruntime-gpu installé) : REELS_OCR_GPU=1
            "EngineConfig.onnxruntime.use_cuda": use_cuda,
        })
    ffmpeg = shutil.which("ffmpeg") or str(Path.home() / ".local/bin/ffmpeg")
    lues: list[str] = []
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(
            [ffmpeg, "-v", "error", "-threads", "1", "-i", video, "-vf", f"fps=1/{intervalle},scale=720:-2,mpdecimate",
             "-fps_mode", "vfr", f"{tmp}/%05d.jpg"],
            check=True,
        )
        for image in sorted(Path(tmp).glob("*.jpg")):
            r = _moteur(str(image))
            lues += [t for t, s in zip(r.txts or (), r.scores or ()) if s >= SCORE_MIN]
    return dedoublonner(lues)


def a_traiter(vault: Path) -> list[tuple[Path, str]]:
    travail = []
    for fiche in lister(vault):
        texte = fiche.read_text(encoding="utf-8")
        video = re.search(r"^!\[\[(reels/[^\]]+)\]\]$", texte, re.MULTILINE)
        if f"\n{TITRE}\n" not in texte and video and (vault / video.group(1)).exists():
            travail.append((fiche, str(vault / video.group(1))))
    return travail


def main() -> int:
    parseur = argparse.ArgumentParser(prog="reels-ocr", description="Ajoute le texte incrusté des vidéos aux fiches.")
    parseur.add_argument("--vault", default=str(Path.home() / "Vault"))
    parseur.add_argument("--intervalle", type=float, default=0.5, help="secondes entre deux images (0.5 par défaut)")
    parseur.add_argument("--processus", type=int, default=max(1, (os.cpu_count() or 4) // 4))
    parseur.add_argument("--limite", type=int, default=0, help="ne traiter que N fiches (essai)")
    args = parseur.parse_args()

    vault = Path(args.vault).expanduser()
    travail = a_traiter(vault)[: args.limite or None]
    fils = max(1, (os.cpu_count() or 4) // args.processus)
    print(f"{len(travail)} fiche(s) à passer à l'OCR, {args.processus} processus × {fils} fils.", flush=True)
    debut = time.time()
    with ProcessPoolExecutor(args.processus) as pool:
        futurs = {pool.submit(_ocr_video, v, args.intervalle, fils): f for f, v in travail}
        for n, futur in enumerate(as_completed(futurs), 1):
            fiche = futurs[futur]
            try:
                lignes = futur.result()
            except Exception as exc:  # une vidéo illisible ne doit pas arrêter le lot
                print(f"[{n}/{len(travail)}] {fiche.stem} : échec — {exc}", flush=True)
                continue
            fiche.write_text(poser_section(fiche.read_text(encoding="utf-8"), lignes), encoding="utf-8")
            print(f"[{n}/{len(travail)}] {fiche.stem} : {len(lignes)} ligne(s) — {time.time() - debut:.0f}s", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
