
import json
import sys
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
import tensorflow as tf

from tensorflow.keras import layers, models, callbacks
from sklearn.metrics import classification_report, ConfusionMatrixDisplay

# =====================================================
# 1. CHEMINS DU PROJET
# =====================================================

DOSSIER = Path(__file__).resolve().parent
RACINE = DOSSIER.parent

DOSSIER_BASE = RACINE / "Base_nettoyee"
DOSSIER_P4 = RACINE / "P4_pretraitement"

sys.path.insert(0, str(DOSSIER_P4))
from pretraitement import charger_donnees, CLASSES

DOSSIER_RESULTATS = DOSSIER / "resultats_cnn"
DOSSIER_RESULTATS.mkdir(exist_ok=True)

FICHIER_MODELE = DOSSIER_RESULTATS / "cnn_v3.keras"
FICHIER_LABELS = DOSSIER_RESULTATS / "labels.json"

EPOCHS = 150
GRAINE = 42

tf.keras.utils.set_random_seed(GRAINE)

# =====================================================
# 2. CHARGEMENT DES DONNEES AVEC P4
# =====================================================

print("\nChargement de la nouvelle base nettoyée...")

train, val, test = charger_donnees(DOSSIER_BASE)

print("Base chargée avec succès !")
print("Classes :", CLASSES)

# =====================================================
# 3. CONSTRUCTION DU CNN
# =====================================================

entree = layers.Input(shape=(128, 128, 3))

x = entree

for filtres in (32, 64, 128, 256):
    x = layers.Conv2D(
        filtres,
        3,
        padding="same",
        use_bias=False
    )(x)

    x = layers.BatchNormalization()(x)
    x = layers.ReLU()(x)
    x = layers.MaxPooling2D()(x)

x = layers.GlobalAveragePooling2D()(x)
x = layers.Dropout(0.4)(x)

sortie = layers.Dense(
    len(CLASSES),
    activation="softmax"
)(x)

modele = models.Model(entree, sortie, name="HandVision_CNN")

modele.compile(
    optimizer=tf.keras.optimizers.Adam(learning_rate=0.001),
    loss="categorical_crossentropy",
    metrics=["accuracy"]
)

modele.summary()

# =====================================================
# 4. ENTRAINEMENT
# =====================================================

arrets = [
    callbacks.EarlyStopping(
        monitor="val_loss",
        patience=20,
        restore_best_weights=True
    ),

    callbacks.ReduceLROnPlateau(
        monitor="val_loss",
        patience=8,
        factor=0.5,
        min_lr=0.00001
    ),

    callbacks.ModelCheckpoint(
        str(FICHIER_MODELE),
        monitor="val_loss",
        save_best_only=True
    )
]

print("\nDébut de l'entraînement du CNN...")

historique = modele.fit(
    train,
    validation_data=val,
    epochs=EPOCHS,
    callbacks=arrets
)

modele.save(FICHIER_MODELE)

print("\nModèle enregistré :", FICHIER_MODELE)

# =====================================================
# 5. ENREGISTREMENT DES LABELS
# =====================================================

with open(FICHIER_LABELS, "w", encoding="utf-8") as fichier:
    json.dump(CLASSES, fichier, ensure_ascii=False, indent=4)

print("Labels enregistrés :", FICHIER_LABELS)

# =====================================================
# 6. COURBES D'APPRENTISSAGE
# =====================================================

for cle in ("loss", "accuracy"):

    plt.figure(figsize=(8, 5))

    plt.plot(historique.history[cle], label="Entraînement")
    plt.plot(historique.history["val_" + cle], label="Validation")

    plt.title("Évolution de " + cle)
    plt.xlabel("Époques")
    plt.ylabel(cle)
    plt.legend()
    plt.grid(True)

    plt.savefig(
        DOSSIER_RESULTATS / f"courbe_{cle}.png",
        dpi=120,
        bbox_inches="tight"
    )

    plt.close()

# =====================================================
# 7. EVALUATION SUR LES DONNEES DE TEST
# =====================================================

print("\nÉvaluation du modèle sur la base de test...")

pertes, precision = modele.evaluate(test, verbose=1)

print(f"\nPrécision finale sur le test : {precision * 100:.2f} %")
print(f"Perte finale sur le test : {pertes:.4f}")

# =====================================================
# 8. RAPPORT ET MATRICE DE CONFUSION
# =====================================================

vrais = []
predictions = []

for images, labels in test:
    probabilites = modele.predict(images, verbose=0)

    vrais.extend(np.argmax(labels.numpy(), axis=1))
    predictions.extend(np.argmax(probabilites, axis=1))

print("\nRapport de classification :\n")

rapport = classification_report(
    vrais,
    predictions,
    labels=range(len(CLASSES)),
    target_names=CLASSES,
    zero_division=0
)

print(rapport)

with open(
    DOSSIER_RESULTATS / "rapport_classification.txt",
    "w",
    encoding="utf-8"
) as fichier:
    fichier.write(rapport)

ConfusionMatrixDisplay.from_predictions(
    vrais,
    predictions,
    labels=range(len(CLASSES)),
    display_labels=CLASSES,
    xticks_rotation=45
)

plt.title("Matrice de confusion - HandVision CNN")
plt.tight_layout()

plt.savefig(
    DOSSIER_RESULTATS / "matrice_confusion.png",
    dpi=150
)

plt.close()

print("\n======================================")
print("ENTRAÎNEMENT TERMINÉ !")
print("======================================")
print("Modèle :", FICHIER_MODELE)
print("Labels :", FICHIER_LABELS)
print("Résultats :", DOSSIER_RESULTATS)
