"""Convertit les images de 2_Base_nettoyee en JPG 128 x 128. Originaux gardés dans originaux/."""

from pathlib import Path

import cv2
import numpy as np

RACINE = Path("2_Base_nettoyee")
nombre = 0

for fichier in [f for f in RACINE.glob("*/*/*") if f.is_file()]:
    # imdecode accepte aussi les noms de fichiers avec accents sous Windows
    image = cv2.imdecode(np.fromfile(fichier, np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        print("Illisible :", fichier)
        continue
    if image.shape[:2] == (128, 128) and fichier.suffix.lower() == ".jpg":
        continue
    h, l = image.shape[:2]
    c = min(h, l)
    y, x = (h - c) // 2, (l - c) // 2
    petite = cv2.resize(
        image[y : y + c, x : x + c], (128, 128), interpolation=cv2.INTER_AREA
    )
    sauvegarde = Path("originaux") / fichier.relative_to(RACINE)
    sauvegarde.parent.mkdir(parents=True, exist_ok=True)
    fichier.replace(sauvegarde)
    cv2.imencode(".jpg", petite)[1].tofile(
        fichier.with_name(f"{fichier.stem}_{fichier.suffix[1:]}_128.jpg")
    )
    nombre += 1

print(f"{nombre} image(s) convertie(s).")
