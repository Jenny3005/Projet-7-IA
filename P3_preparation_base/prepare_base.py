"""Prépare 2_Base_nettoyee (compatible avec pretraitement.py).

python preparer_base.py train     (puis val, test) : capture des images
python preparer_base.py verifier  : écarte les images défectueuses et compte
Touches : 1-9, a, b = classe, 0 = pause, q = quitter
"""
import hashlib
import sys
import time
from pathlib import Path

import cv2

CLASSES = ["appel", "aucun_geste", "coeur", "corne", "deux_pouces",
           "main_ouverte", "ok", "poing", "pouce", "un_doigt", "v"]
SPLITS = ("train", "val", "test")
RACINE = Path("2_Base_nettoyee")
REJETS = Path("rejets")
TAILLE = (128, 128)
CAMERA = 0  # numéro de la caméra DroidCam
INTERVALLE = 0.3  # secondes entre deux images


def carre_central(image):
    h, l = image.shape[:2]
    c = min(h, l)
    return (l - c) // 2, (h - c) // 2, c


def collecter(split):
    camera = cv2.VideoCapture(CAMERA)
    touches = dict(zip("123456789ab", CLASSES))
    classe, suivant, nombre = None, 0.0, 0
    while True:
        ok, image = camera.read()
        if not ok:
            print("Webcam inaccessible.")
            break
        image = cv2.flip(image, 1)
        x, y, c = carre_central(image)
        if classe and time.time() >= suivant:
            petite = cv2.resize(image[y:y + c, x:x + c], TAILLE, interpolation=cv2.INTER_AREA)
            cv2.imwrite(str(RACINE / split / classe / f"{time.time_ns()}.jpg"), petite)
            nombre += 1
            suivant = time.time() + INTERVALLE

        vue = image.copy()
        cv2.rectangle(vue, (x, y), (x + c - 1, y + c - 1), (0, 255, 0), 2)
        texte = f"{split} / {classe}: {nombre}" if classe else f"{split} : pause"
        cv2.putText(vue, texte, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
        cv2.imshow("Collecte", vue)

        touche = chr(cv2.waitKey(1) & 0xFF)
        if touche == "q":
            break
        if touche == "0":
            classe = None
        elif touche in touches:
            classe = touches[touche]
            nombre = len(list((RACINE / split / classe).glob("*.jpg")))
            suivant = time.time() + 2  # 2 s pour placer la main
    camera.release()
    cv2.destroyAllWindows()


def verifier():
    vues = set()
    rejetees = 0
    comptes = {(s, c): 0 for s in SPLITS for c in CLASSES}
    # test et val d'abord : un doublon est ainsi retiré de train
    for split in ("test", "val", "train"):
        for classe in CLASSES:
            for fichier in sorted((RACINE / split / classe).iterdir()):
                image = cv2.imread(str(fichier))
                empreinte = None if image is None else hashlib.md5(image.tobytes()).hexdigest()
                if image is None or image.shape[:2] != TAILLE or empreinte in vues:
                    cible = REJETS / split / classe
                    cible.mkdir(parents=True, exist_ok=True)
                    fichier.replace(cible / fichier.name)
                    rejetees += 1
                else:
                    vues.add(empreinte)
                    comptes[split, classe] += 1

    print(f"{'classe':<16}{'train':>7}{'val':>7}{'test':>7}{'total':>7}")
    for classe in CLASSES:
        n = [comptes[s, classe] for s in SPLITS]
        print(f"{classe:<16}" + "".join(f"{v:>7}" for v in n) + f"{sum(n):>7}")
    print(f"Total : {sum(comptes.values())} images en 128 x 128. Écartées : {rejetees}")
    vides = [f"{s}/{c}" for (s, c), n in comptes.items() if n == 0]
    if vides:
        print("Dossiers encore vides :", ", ".join(vides))


if __name__ == "__main__":
    for s in SPLITS:
        for c in CLASSES:
            (RACINE / s / c).mkdir(parents=True, exist_ok=True)
    action = sys.argv[1] if len(sys.argv) == 2 else ""
    if action in SPLITS:
        collecter(action)
    elif action == "verifier":
        verifier()
    else:
        sys.exit("Usage : python preparer_base.py train | val | test | verifier")