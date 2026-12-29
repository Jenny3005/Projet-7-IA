"""HandVision AI : conception et entraînement du CNN.
Usage : python train.py /chemin/vers/Base_nettoyee [mobilenet]
Attendu : Base_nettoyee/{entrainement,validation,test}/<geste>/*.jpg
"""
import sys, json
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
import tensorflow as tf
from PIL import Image, ImageOps
from tensorflow.keras import layers, models, callbacks
from sklearn.metrics import classification_report, ConfusionMatrixDisplay

TAILLE, LOT = (128, 128), 32
SOURCE = Path(sys.argv[1])
MODE = "mobilenet" if "mobilenet" in sys.argv[2:] else "cnn"
LOCAL = Path("base_128_carre")
SPLITS = ("entrainement", "validation", "test")
tf.keras.utils.set_random_seed(42)

# 1. Copie réduite en 128x128 (les photos brutes sont trop lourdes à relire)
for split in SPLITS:
    for dossier in sorted((SOURCE / split).iterdir()):
        if not dossier.is_dir():
            continue
        cible = LOCAL / split / dossier.name
        cible.mkdir(parents=True, exist_ok=True)
        n = 0
        for f in dossier.iterdir():
            if f.suffix.lower() not in (".jpg", ".jpeg", ".png"):
                continue
            sortie = cible / (f.name + ".png")
            if not sortie.exists():
                try:
                    img = ImageOps.exif_transpose(Image.open(f)).convert("RGB")
                    # recadrage carré centré puis 128x128 (plan du groupe)
                    ImageOps.fit(img, TAILLE).save(sortie)
                except OSError:
                    print("Image illisible :", f)
                    continue
            n += 1
        print(f"{split:13s} {dossier.name:14s} {n} images")

def charger(split, classes=None, melanger=False):
    return tf.keras.utils.image_dataset_from_directory(
        LOCAL / split, image_size=TAILLE, batch_size=LOT,
        label_mode="int", class_names=classes, shuffle=melanger)

train = charger("entrainement", melanger=True)
classes = train.class_names
val, test = charger("validation", classes), charger("test", classes)

# 2. Modèle (pas de miroir horizontal : le sens de certains gestes compte)
entree = layers.Input(shape=TAILLE + (3,))
x = layers.RandomRotation(0.08)(entree)
x = layers.RandomZoom(0.2)(x)
x = layers.RandomTranslation(0.15, 0.15)(x)
x = layers.RandomBrightness(0.25)(x)
x = layers.RandomContrast(0.25)(x)
if MODE == "cnn":
    x = layers.Rescaling(1 / 255)(x)
    for filtres in (32, 64, 128, 256):
        x = layers.Conv2D(filtres, 3, padding="same", use_bias=False)(x)
        x = layers.BatchNormalization(momentum=0.9)(x)
        x = layers.ReLU()(x)
        x = layers.MaxPooling2D()(x)
else:
    x = layers.Rescaling(1 / 127.5, offset=-1)(x)
    base = tf.keras.applications.MobileNetV2(
        input_shape=TAILLE + (3,), include_top=False, weights="imagenet")
    base.trainable = False
    x = base(x, training=False)
x = layers.GlobalAveragePooling2D()(x)
x = layers.Dropout(0.4)(x)
modele = models.Model(entree, layers.Dense(len(classes), activation="softmax")(x))
modele.compile(optimizer=tf.keras.optimizers.Adam(1e-3),
               loss="sparse_categorical_crossentropy", metrics=["accuracy"])
modele.summary()

# 3. Entraînement
fichier = "cnn_v1.keras" if MODE == "cnn" else "mobilenet_v1.keras"
h = modele.fit(train, validation_data=val, epochs=150, callbacks=[
    callbacks.EarlyStopping(patience=25, start_from_epoch=40,
                            restore_best_weights=True),
    callbacks.ReduceLROnPlateau(patience=12, factor=0.5),
    callbacks.ModelCheckpoint(fichier, save_best_only=True)])
modele.save(fichier)
with open("labels.json", "w", encoding="utf-8") as f:
    json.dump(classes, f, ensure_ascii=False)

# 4. Courbes et évaluation sur le test
for cle in ("loss", "accuracy"):
    plt.figure()
    plt.plot(h.history[cle], label="entraînement")
    plt.plot(h.history["val_" + cle], label="validation")
    plt.title(cle); plt.xlabel("époque"); plt.legend()
    plt.savefig(f"courbe_{cle}_{MODE}.png")

vrai = np.concatenate([y.numpy() for _, y in test])
pred = modele.predict(test).argmax(axis=1)
ids = range(len(classes))
print(classification_report(vrai, pred, labels=ids, target_names=classes, zero_division=0))
ConfusionMatrixDisplay.from_predictions(
    vrai, pred, labels=ids, display_labels=classes, xticks_rotation=45)
plt.tight_layout()
plt.savefig(f"confusion_{MODE}.png")
