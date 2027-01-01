"""Points MediaPipe de toutes les photos gardées (base.csv), avec la même détection que le modèle.

    python points.py Images_brutes.zip base.csv POINTS.json
"""
import csv
import io
import json
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "shared"))
PREFIXE = "handvision-images-brutes/"


def demarrer(chemin_zip):
    global archive, detecteur, mp
    import mediapipe as mp
    from mediapipe.tasks import python as mp_python
    from mediapipe.tasks.python import vision
    archive = zipfile.ZipFile(chemin_zip)
    detecteur = vision.HandLandmarker.create_from_options(vision.HandLandmarkerOptions(
        base_options=mp_python.BaseOptions(
            model_asset_path=str(RACINE / "ENGINE/P3_preparation_base/hand_landmarker.task")),
        num_hands=2, min_hand_detection_confidence=0.3, min_hand_presence_confidence=0.3))


def lire(nom):
    """(nom, largeur, hauteur, mains en pixels, profondeur des points)"""
    from PIL import Image, ImageOps

    from handvision_commun.squelette import trouver_deux_mains
    rgb = np.array(ImageOps.exif_transpose(Image.open(io.BytesIO(archive.read(nom)))).convert("RGB"))
    profondeur = []

    def detecter(vue):
        mains = detecteur.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=vue)).hand_landmarks
        profondeur[:] = [[p.z for p in main] for main in mains]
        return mains

    mains = trouver_deux_mains(detecter, rgb)
    return (nom, rgb.shape[1], rgb.shape[0], [m.round(2).tolist() for m in mains],
            profondeur if len(profondeur) == len(mains) else [])


if __name__ == "__main__":
    photos, base, sortie = sys.argv[1:]
    with open(base, encoding="utf-8") as f:
        noms = [ligne["fichier"].split(PREFIXE)[1] for ligne in csv.DictReader(f)]
    with ProcessPoolExecutor(4, initializer=demarrer, initargs=(photos,)) as groupe:
        resultat = list(groupe.map(lire, noms, chunksize=16))
    Path(sortie).write_text(json.dumps(resultat))
    print(len(resultat), "photos, main trouvée :", sum(bool(r[3]) for r in resultat))
