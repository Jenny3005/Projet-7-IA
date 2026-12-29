import os
import time
from collections import deque, Counter

import cv2
import numpy as np

# ---------- Réglages ----------
MODELE = "cnn_v1.keras"      # fichier du modèle, à mettre à côté de ce script
# Ordre alphabétique des dossiers, comme dans Keras (à confirmer avec train.class_names)
CLASSES = ["appel", "aucun_geste", "coeur", "corne", "deux_pouces",
           "main_ouverte", "ok", "poing", "pouce", "un_doigt", "v"]
SEUIL = 0.60                 # confiance minimale pour accepter une prédiction
LISSAGE = 7                  # nombre d'images utilisées pour stabiliser l'affichage
DIVISER_PAR_255 = False      # False si le modèle contient déjà la couche Rescaling(1./255)
# ------------------------------

modele = None
if os.path.exists(MODELE):
    from tensorflow import keras
    modele = keras.models.load_model(MODELE)
    print("Modèle chargé :", MODELE)
else:
    print("Modèle introuvable : mode test caméra (aucune prédiction).")


def declencher_action(geste):
    # À remplacer par le module d'actions (P10)
    print("ACTION pour le geste :", geste)


historique = deque(maxlen=LISSAGE)
dernier_geste = None

cam = cv2.VideoCapture(0)
if not cam.isOpened():
    raise SystemExit("Impossible d'ouvrir la webcam.")
print("Appuyez sur Q pour quitter.")

t_prec = time.time()
fps = 0.0
while True:
    ok, image = cam.read()
    if not ok:
        break
    h, w = image.shape[:2]

    # Zone de capture : le plus grand carré centré (assez large pour deux mains)
    cote = min(h, w)
    x0, y0 = (w - cote) // 2, (h - cote) // 2
    zone = image[y0:y0 + cote, x0:x0 + cote]

    # Même prétraitement que l'entraînement : carré, 128x128, BGR vers RGB
    petite = cv2.resize(zone, (128, 128))
    rgb = cv2.cvtColor(petite, cv2.COLOR_BGR2RGB)
    entree = np.expand_dims(rgb.astype("float32"), axis=0)
    if DIVISER_PAR_255:
        entree /= 255.0

    geste = None
    texte = "Mode test camera"
    brut = ""
    if modele is not None:
        probas = modele.predict(entree, verbose=0)[0]
        i = int(np.argmax(probas))
        confiance = float(probas[i])
        brut = f"brut : {CLASSES[i]} ({confiance:.0%})"
        historique.append(CLASSES[i] if confiance >= SEUIL else "incertain")

        label, nb = Counter(historique).most_common(1)[0]
        stable = len(historique) == LISSAGE and nb >= LISSAGE // 2 + 1
        if stable and label not in ("incertain", "aucun_geste"):
            geste = label
        texte = geste if geste else "Aucun geste"

        # une action n'est déclenchée qu'une fois, quand le geste change
        if geste and geste != dernier_geste:
            declencher_action(geste)
        dernier_geste = geste

    # Affichage (le texte OpenCV ne gère pas les accents)
    cv2.rectangle(image, (x0, y0), (x0 + cote, y0 + cote), (0, 255, 0), 2)
    cv2.putText(image, texte, (x0 + 10, y0 + 40), cv2.FONT_HERSHEY_SIMPLEX,
                1.1, (0, 255, 0) if geste else (0, 165, 255), 3)
    if brut:
        cv2.putText(image, brut, (x0 + 10, y0 + cote - 15), cv2.FONT_HERSHEY_SIMPLEX,
                    0.6, (255, 255, 255), 2)
    image[10:138, w - 138:w - 10] = petite          # aperçu de ce que voit le modèle

    maintenant = time.time()
    fps = 0.9 * fps + 0.1 / max(maintenant - t_prec, 1e-6)
    t_prec = maintenant
    cv2.putText(image, f"{fps:.0f} FPS", (10, 25), cv2.FONT_HERSHEY_SIMPLEX,
                0.7, (255, 255, 255), 2)

    cv2.imshow("Reconnaissance de gestes", image)
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cam.release()
cv2.destroyAllWindows()