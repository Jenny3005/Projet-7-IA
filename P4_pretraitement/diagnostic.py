import json, sys
from pathlib import Path
import numpy as np
from tensorflow import keras
from pretraitement import charger_donnees, CLASSES

res = Path(__file__).resolve().parent.parent / "P5_cnn_construction" / "resultats_cnn"
modele = keras.models.load_model(res / "cnn_v3.keras")
labels = json.loads((res / "labels.json").read_text(encoding="utf-8"))

print("Même ordre des classes :", labels == CLASSES)
modele.summary()

_, _, test = charger_donnees(sys.argv[1])
matrice = np.zeros((len(CLASSES), len(CLASSES)), dtype=int)
for images, y in test:
    p = modele.predict(images, verbose=0)
    for vrai, pred in zip(np.argmax(y, axis=1), np.argmax(p, axis=1)):
        matrice[vrai, pred] += 1

for i, nom in enumerate(CLASSES):
    print(f"{nom:13s} {matrice[i, i]}/{matrice[i].sum()}  "
          f"souvent prédit : {CLASSES[matrice[i].argmax()]}")
print("Précision globale :", matrice.trace() / matrice.sum())