import csv
import os
import time
import urllib.request

import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

# Modifiez les noms des gestes ici
GESTES = {
    "1": "main_ouverte",
    "2": "poing",
    "3": "pouce_leve",
    "4": "victoire",
    "5": "ok",
}
FICHIER = "gestes.csv"
INTERVALLE = 0.1  # secondes entre deux échantillons
MODELE = "hand_landmarker.task"
URL = (
    "https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
    "hand_landmarker/float16/1/hand_landmarker.task"
)


def normaliser(points, largeur, hauteur):
    """Poignet à l'origine, puis mise à l'échelle entre -1 et 1."""
    x0, y0, z0 = points[0].x, points[0].y, points[0].z
    valeurs = []
    for p in points:
        valeurs += [(p.x - x0) * largeur, (p.y - y0) * hauteur, (p.z - z0) * largeur]
    echelle = max(abs(v) for v in valeurs) or 1.0
    return [v / echelle for v in valeurs]


def main():
    if not os.path.exists(MODELE):
        print("Téléchargement du modèle...")
        urllib.request.urlretrieve(URL, MODELE)

    options = vision.HandLandmarkerOptions(
        base_options=python.BaseOptions(model_asset_path=MODELE), num_hands=1
    )

    nouveau = not os.path.exists(FICHIER)
    session = int(time.time())
    compteurs = {nom: 0 for nom in GESTES.values()}
    geste, dernier = None, 0.0

    camera = cv2.VideoCapture(0)
    with vision.HandLandmarker.create_from_options(options) as detecteur, open(
        FICHIER, "a", newline="", encoding="utf-8"
    ) as f:
        ecrivain = csv.writer(f)
        if nouveau:
            colonnes = [f"{axe}{i}" for i in range(21) for axe in "xyz"]
            ecrivain.writerow(["label", "session", "main"] + colonnes)

        while True:
            ok, image = camera.read()
            if not ok:
                print("Webcam inaccessible.")
                break
            image = cv2.flip(image, 1)
            h, l = image.shape[:2]
            rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            resultat = detecteur.detect(
                mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
            )

            if resultat.hand_landmarks:
                points = resultat.hand_landmarks[0]
                for p in points:
                    cv2.circle(image, (int(p.x * l), int(p.y * h)), 4, (0, 255, 0), -1)
                if geste and time.time() - dernier >= INTERVALLE:
                    main_detectee = resultat.handedness[0][0].category_name
                    ecrivain.writerow(
                        [geste, session, main_detectee] + normaliser(points, l, h)
                    )
                    compteurs[geste] += 1
                    dernier = time.time()

            texte = f"{geste}: {compteurs[geste]}" if geste else "Pause (touches 1-5)"
            cv2.putText(
                image, texte, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2
            )
            cv2.imshow("Collecte", image)

            touche = chr(cv2.waitKey(1) & 0xFF)
            if touche == "q":
                break
            if touche == "0":
                geste = None
            elif touche in GESTES:
                geste = GESTES[touche]

    camera.release()
    cv2.destroyAllWindows()
    print("Échantillons ajoutés :", compteurs)


if __name__ == "__main__":
    main()
