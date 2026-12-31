"""P8 - Robustesse : precision du modele cnn_v3 sur des images perturbees."""
from google.colab import drive
drive.mount('/content/drive')

import os, cv2, numpy as np, PIL.Image, PIL.ImageOps, tensorflow as tf

PROJET = '/content/drive/MyDrive/Projet 7 IA/'
TEST = PROJET + 'Base_nettoyee/test'
EXTRA = '/content/drive/MyDrive/photos_extra'
SORTIE = '/content/drive/MyDrive/tableau_robustesse.csv'
classes = sorted(os.listdir(TEST))
rng = np.random.default_rng(42)


def preparer(chemin):
    """Carre au centre, puis reduction a 128 x 128."""
    a = np.array(PIL.ImageOps.exif_transpose(PIL.Image.open(chemin)).convert('RGB'))
    h, w = a.shape[:2]
    c = min(h, w)
    a = a[(h - c) // 2:(h + c) // 2, (w - c) // 2:(w + c) // 2]
    return cv2.resize(a, (128, 128), interpolation=cv2.INTER_AREA)


def charger(dossier):
    images, labels = [], []
    for i, classe in enumerate(classes):
        d = os.path.join(dossier, classe)
        for f in os.listdir(d):
            images.append(preparer(os.path.join(d, f)))
            labels.append(i)
    return images, np.array(labels)


def tourner(im, angle=0, zoom=1.0):
    m = cv2.getRotationMatrix2D((64, 64), angle, zoom)
    return cv2.warpAffine(im, m, (128, 128), borderMode=cv2.BORDER_REFLECT)


tests = {
    "Normale": lambda im: im,
    "Flou": lambda im: cv2.GaussianBlur(im, (5, 5), 0),
    "Lumiere faible": lambda im: cv2.convertScaleAbs(im, alpha=0.4),
    "Rotation +20": lambda im: tourner(im, angle=20),
    "Rotation -20": lambda im: tourner(im, angle=-20),
    "Zoom x1.3": lambda im: tourner(im, zoom=1.3),
    "Bruit": lambda im: np.clip(im + rng.normal(0, 25, im.shape), 0, 255).astype(np.uint8),
}

modele = tf.keras.models.load_model(PROJET + 'Resultats/resultats_cnn/cnn_v3.keras')


def mesurer(nom, images, labels):
    x = np.array(images, dtype=np.float32) / 255
    p = 100 * np.mean(modele.predict(x, verbose=0).argmax(1) == labels)
    return f"{nom},{p:.1f}"


images, labels = charger(TEST)
lignes = ["Condition,cnn_v3"]
lignes += [mesurer(nom, [f(im) for im in images], labels) for nom, f in tests.items()]
x_e, y_e = charger(EXTRA)
lignes.append(mesurer(f"Photos supplementaires ({len(y_e)})", x_e, y_e))

print("\n".join(lignes))
with open(SORTIE, 'w') as fichier:
    fichier.write("\n".join(lignes))
