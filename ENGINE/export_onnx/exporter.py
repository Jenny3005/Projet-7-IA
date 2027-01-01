"""Convertit un CNN .keras du projet en ONNX, le format chargé par le BACKEND.

Le serveur n'a ainsi pas besoin de TensorFlow (image Docker et mémoire réduites).
Le fichier ONNX est comparé au modèle d'origine avant d'être accepté.

    pip install -r requirements.txt
    python exporter.py cnn_v4.keras --recadrage main --precision 0.80 \\
        --protocole "personnes jamais vues à l'entraînement"

--recadrage doit être celui de l'entraînement : « centre » (cnn_v3), « main »
ou « squelette » (cnn_v4_squelette).
"""
import os

os.environ.setdefault("KERAS_BACKEND", "jax")  # bien plus léger que TensorFlow

import argparse
import json
from pathlib import Path

import keras
import numpy as np
import onnx
import onnxruntime
from onnx import TensorProto, helper, numpy_helper

RACINE = Path(__file__).resolve().parents[2]
SORTIE = RACINE / "BACKEND" / "modele"


def convertir(modele):
    """Traduit les couches utilisées par les CNN du projet (train.py, entrainement.py)."""
    noeuds, poids = [], []
    courant = "image"

    def ajouter(op, entrees=(), **attributs):
        nonlocal courant
        sortie = f"t{len(noeuds)}"
        noeuds.append(helper.make_node(op, [courant, *entrees], [sortie], **attributs))
        courant = sortie

    def constante(valeur):
        nom = f"p{len(poids)}"
        poids.append(numpy_helper.from_array(np.asarray(valeur, np.float32), nom))
        return nom

    ajouter("Transpose", perm=[0, 3, 1, 2])  # Keras : canaux à la fin ; ONNX : au début
    for couche in modele.layers:
        genre = type(couche).__name__
        if genre in ("InputLayer", "Dropout"):
            continue
        if genre == "Conv2D":
            if (couche.padding, couche.strides, couche.kernel_size) != ("same", (1, 1), (3, 3)):
                raise ValueError(f"{couche.name} : seule la convolution 3x3 « same » est gérée")
            valeurs = [np.asarray(w) for w in couche.get_weights()]
            entrees = [constante(valeurs[0].transpose(3, 2, 0, 1))]
            entrees += [constante(v) for v in valeurs[1:]]
            ajouter("Conv", entrees, kernel_shape=[3, 3], pads=[1, 1, 1, 1])
            activation = couche.activation.__name__
        elif genre == "BatchNormalization":
            ajouter("BatchNormalization", [constante(w) for w in couche.get_weights()],
                    epsilon=float(couche.epsilon))
            activation = "linear"
        elif genre == "ReLU":
            activation = "relu"
        elif genre == "MaxPooling2D":
            ajouter("MaxPool", kernel_shape=list(couche.pool_size), strides=list(couche.strides))
            activation = "linear"
        elif genre == "GlobalAveragePooling2D":
            ajouter("GlobalAveragePool")
            ajouter("Flatten")
            activation = "linear"
        elif genre == "Dense":
            noyau, biais = couche.get_weights()
            ajouter("Gemm", [constante(np.transpose(noyau)), constante(biais)], transB=1)
            activation = couche.activation.__name__
        else:
            raise ValueError(f"Couche non gérée : {genre} ({couche.name})")
        if activation == "relu":
            ajouter("Relu")
        elif activation == "softmax":
            ajouter("Softmax", axis=-1)
        elif activation != "linear":
            raise ValueError(f"Activation non gérée : {activation}")

    _, h, l, c = modele.input_shape
    graphe = helper.make_graph(
        noeuds, "handvision",
        [helper.make_tensor_value_info("image", TensorProto.FLOAT, [None, h, l, c])],
        [helper.make_tensor_value_info(courant, TensorProto.FLOAT, [None, modele.output_shape[-1]])],
        poids)
    resultat = helper.make_model(graphe, opset_imports=[helper.make_opsetid("", 17)], ir_version=8)
    onnx.checker.check_model(resultat)
    return resultat


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("keras", type=Path)
    p.add_argument("--nom", help="par défaut, le nom du fichier")
    p.add_argument("--recadrage", choices=["centre", "main", "squelette"], required=True)
    p.add_argument("--precision", type=float, required=True, help="entre 0 et 1")
    p.add_argument("--protocole", required=True, help="comment la précision a été mesurée")
    p.add_argument("--labels", type=Path,
                   default=RACINE / "ENGINE/P5_cnn_construction/resultats_cnn/labels.json")
    a = p.parse_args()

    classes = json.loads(a.labels.read_text(encoding="utf-8"))
    modele = keras.models.load_model(a.keras, compile=False)
    if modele.output_shape[-1] != len(classes):
        p.error(f"{modele.output_shape[-1]} sorties pour {len(classes)} classes")
    octets = convertir(modele).SerializeToString()

    essais = np.random.default_rng(0).random((8, *modele.input_shape[1:]), np.float32)
    attendu = np.asarray(modele(essais, training=False))
    session = onnxruntime.InferenceSession(octets, providers=["CPUExecutionProvider"])
    ecart = float(np.abs(attendu - session.run(None, {"image": essais})[0]).max())
    print(f"Écart maximal Keras / ONNX : {ecart:.2e}")
    if ecart > 1e-4:
        raise SystemExit("Écart trop grand : rien n'a été écrit.")

    SORTIE.mkdir(parents=True, exist_ok=True)
    (SORTIE / "handvision.onnx").write_bytes(octets)
    fiche = {"nom": a.nom or a.keras.stem, "recadrage": a.recadrage, "precision": a.precision,
             "protocole": a.protocole, "classes": classes}
    (SORTIE / "modele.json").write_text(
        json.dumps(fiche, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Écrit dans {SORTIE} ({len(octets) / 1e6:.1f} Mo)")


if __name__ == "__main__":
    main()
