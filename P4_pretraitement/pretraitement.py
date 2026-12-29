"""P4 : chargement, normalisation et augmentation (Projet 7, 11 classes).

Utilisation par P5, P6, P7 (images déjà entre 0 et 1) :
    from pretraitement import charger_donnees
    train, val, test = charger_donnees("chemin/vers/2_Base_nettoyee")

Utilisation par P9 (une image OpenCV) :
    from pretraitement import pretraiter_image
    proba = modele.predict(pretraiter_image(zone_main), verbose=0)

Test rapide :
    python pretraitement.py chemin/vers/2_Base_nettoyee
"""

import sys
from pathlib import Path

import cv2
import numpy as np
import tensorflow as tf
from tensorflow.keras import layers

TAILLE = (128, 128)
CLASSES = [
    "appel",
    "aucun_geste",
    "coeur",
    "corne",
    "deux_pouces",
    "main_ouverte",
    "ok",
    "poing",
    "pouce",
    "un_doigt",
    "v",
]  # ordre alphabétique
BATCH = 32
GRAINE = 42

_couches = [
    layers.RandomRotation(0.04, fill_mode="nearest"),  # environ ±15°
    layers.RandomTranslation(0.1, 0.1, fill_mode="nearest"),  # décalage 10 %
    layers.RandomZoom((-0.15, 0.15), fill_mode="nearest"),  # zoom 15 %
    layers.RandomBrightness(0.2, value_range=(0.0, 1.0)),  # luminosité
]
# pas de retournement horizontal
augmentation = tf.keras.Sequential(_couches, name="augmentation")


normalisation = layers.Rescaling(1.0 / 255)


def _normaliser(image, label):
    return normalisation(image), label


def _augmenter(images, labels):
    images = augmentation(images, training=True)
    return tf.clip_by_value(images, 0.0, 1.0), labels


def _charger(dossier, entrainement):
    if not Path(dossier).is_dir():
        raise FileNotFoundError(f"Dossier introuvable : {dossier}")
    ds = tf.keras.utils.image_dataset_from_directory(
        dossier,
        class_names=CLASSES,
        label_mode="categorical",  # perte : categorical_crossentropy
        color_mode="rgb",
        image_size=TAILLE,
        crop_to_aspect_ratio=True,  # recadre au centre, sans déformer la main
        batch_size=None,
        shuffle=entrainement,
        seed=GRAINE,
    )
    ds = ds.map(_normaliser, num_parallel_calls=tf.data.AUTOTUNE).cache()
    if entrainement:
        ds = ds.shuffle(2000, seed=GRAINE)
    ds = ds.batch(BATCH)
    if entrainement:  # augmentation sur l'entraînement uniquement
        ds = ds.map(_augmenter, num_parallel_calls=tf.data.AUTOTUNE)
    return ds.prefetch(tf.data.AUTOTUNE)


def _trouver(racine, *noms):
    for nom in noms:
        if (racine / nom).is_dir():
            return racine / nom
    raise FileNotFoundError(f"Aucun dossier {noms} dans {racine}")


def charger_donnees(racine):
    racine = Path(racine)
    return (
        _charger(_trouver(racine, "train", "entrainement"), True),
        _charger(_trouver(racine, "val", "validation"), False),
        _charger(_trouver(racine, "test"), False),
    )


def pretraiter_image(image_bgr):
    """Image OpenCV (BGR, 0-255) -> tableau (1, 128, 128, 3) RGB entre 0 et 1."""
    h, l = image_bgr.shape[:2]
    c = min(h, l)
    y, x = (h - c) // 2, (l - c) // 2
    carre = image_bgr[y : y + c, x : x + c]
    rgb = cv2.cvtColor(carre, cv2.COLOR_BGR2RGB)
    rgb = cv2.resize(rgb, TAILLE, interpolation=cv2.INTER_AREA)
    return np.expand_dims(rgb.astype(np.float32) / 255.0, axis=0)


if __name__ == "__main__":
    import matplotlib.pyplot as plt

    if len(sys.argv) != 2:
        sys.exit("Usage : python pretraitement.py chemin/vers/2_Base_nettoyee")
    train, val, test = charger_donnees(sys.argv[1])
    images, labels = next(iter(train))
    print("Forme :", images.shape)
    print("Min / max :", float(tf.reduce_min(images)), float(tf.reduce_max(images)))

    # Planche d'exemples augmentés (utile pour le rapport)
    plt.figure(figsize=(9, 9))
    for i in range(min(9, len(images))):
        plt.subplot(3, 3, i + 1)
        plt.imshow(images[i].numpy())
        plt.title(CLASSES[int(tf.argmax(labels[i]))])
        plt.axis("off")
    plt.tight_layout()
    plt.savefig("exemples_augmentation.png", dpi=120)
    print("Image enregistrée : exemples_augmentation.png")
