"""Crée dataset/{train,val,test}/<classe>/ et y enregistre des images.

Usage   : python collecte_images.py train   (puis val, puis test)
          python collecte_images.py bilan
Touches : 1-9, a, b = enregistrer une classe, 0 = pause, q = quitter
"""
import os
import sys
import time

import cv2

# Remplacez par les noms de vos 11 gestes (sans accents ni espaces)
CLASSES = [f"classe_{i:02d}" for i in range(1, 12)]
TOUCHES = dict(zip("123456789ab", CLASSES))
CAMERA = 0  # mettez le numéro qui fonctionne avec DroidCam
INTERVALLE = 0.2  # secondes entre deux images
TAILLE = (128, 128)


def pretraiter(img):
    """Recadre au carré (centre) sans déformer, puis redimensionne en 128 x 128."""
    h, l = img.shape[:2]
    c = min(h, l)
    y, x = (h - c) // 2, (l - c) // 2
    return cv2.resize(img[y:y + c, x:x + c], TAILLE, interpolation=cv2.INTER_AREA)


def bilan():
    """Vérifie chaque image et affiche le nombre d'images par classe."""
    totaux = {s: 0 for s in ("train", "val", "test")}
    erreurs = 0
    print(f"\n{'classe':<20}{'train':>7}{'val':>7}{'test':>7}{'total':>7}")
    for classe in CLASSES:
        nombres = []
        for s in totaux:
            dossier = os.path.join("dataset", s, classe)
            n = 0
            for nom in os.listdir(dossier):
                img = cv2.imread(os.path.join(dossier, nom))
                if img is not None and img.shape[:2] == TAILLE:
                    n += 1
                else:
                    erreurs += 1
            nombres.append(n)
            totaux[s] += n
        print(f"{classe:<20}" + "".join(f"{n:>7}" for n in nombres) + f"{sum(nombres):>7}")
    valeurs = list(totaux.values())
    print(f"{'TOTAL':<20}" + "".join(f"{n:>7}" for n in valeurs) + f"{sum(valeurs):>7}")
    if erreurs:
        print(f"ATTENTION : {erreurs} fichier(s) illisible(s) ou pas en 128 x 128 (non comptés).")
    elif sum(valeurs):
        print(f"Confirmé : les {sum(valeurs)} images sont en 128 x 128.")
    else:
        print("Aucune image pour le moment.")

for split in ("train", "val", "test"):
    for classe in CLASSES:
        os.makedirs(os.path.join("dataset", split, classe), exist_ok=True)

if sys.argv[1:] == ["bilan"]:
    bilan()
    sys.exit()

if len(sys.argv) != 2 or sys.argv[1] not in ("train", "val", "test"):
    sys.exit("Dossiers créés. Pour collecter : python collecte_images.py train (ou val, test)")
split = sys.argv[1]

camera = cv2.VideoCapture(CAMERA)
classe, dernier, compteur = None, 0.0, 0

while True:
    ok, image = camera.read()
    if not ok:
        print("Webcam inaccessible.")
        break
    image = cv2.flip(image, 1)

    if classe and time.time() - dernier >= INTERVALLE:
        dossier = os.path.join("dataset", split, classe)
        cv2.imwrite(os.path.join(dossier, f"{time.time_ns()}.jpg"), pretraiter(image))
        compteur = len(os.listdir(dossier))
        dernier = time.time()

    affichage = image.copy()  # le texte n'est pas enregistré dans les images
    texte = f"{split} / {classe}: {compteur}" if classe else f"{split} : pause"
    h, l = image.shape[:2]
    c = min(h, l)
    x, y = (l - c) // 2, (h - c) // 2  # zone qui sera enregistrée
    cv2.rectangle(affichage, (x, y), (x + c - 1, y + c - 1), (0, 255, 0), 2)
    cv2.putText(affichage, texte, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
    cv2.imshow("Collecte", affichage)

    touche = chr(cv2.waitKey(1) & 0xFF)
    if touche == "q":
        break
    if touche == "0":
        classe = None
    elif touche in TOUCHES:
        classe = TOUCHES[touche]

camera.release()
cv2.destroyAllWindows()
bilan()