from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import tensorflow as tf
from PIL import Image, ImageOps
from sklearn.metrics import (
    accuracy_score, classification_report, confusion_matrix,
    precision_recall_fscore_support
)

IMAGE_SIZE = (128, 128)
EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp"}


def load_classes(labels_path: Path) -> list[str]:
    with labels_path.open("r", encoding="utf-8") as f:
        labels = json.load(f)
    if not isinstance(labels, list) or not labels:
        raise ValueError("labels.json doit contenir une liste non vide de classes.")
    return labels


def load_test_set(test_dir: Path, classes: list[str]):
    """Reproduit le redimensionnement carré 128x128 utilisé lors de la préparation P5."""
    images, y_true, paths = [], [], []
    for class_id, class_name in enumerate(classes):
        class_dir = test_dir / class_name
        if not class_dir.is_dir():
            raise FileNotFoundError(f"Dossier de classe absent : {class_dir}")
        files = sorted(p for p in class_dir.rglob("*")
                       if p.is_file() and p.suffix.lower() in EXTENSIONS)
        for path in files:
            try:
                with Image.open(path) as source:
                    image = ImageOps.exif_transpose(source).convert("RGB")
                    image = ImageOps.fit(image, IMAGE_SIZE)  # recadrage carré + 128x128
                    array = np.asarray(image, dtype=np.float32)  # 0..255
                images.append(array)
                y_true.append(class_id)
                paths.append(path)
            except Exception as exc:
                print(f"[IGNORÉ] {path}: {exc}")

    if not images:
        raise RuntimeError("Aucune image de test valide n'a été trouvée.")
    return np.stack(images), np.asarray(y_true, dtype=np.int64), paths


def save_confusion(y_true, y_pred, classes, out_dir):
    cm = confusion_matrix(y_true, y_pred, labels=np.arange(len(classes)))
    row_sums = cm.sum(axis=1, keepdims=True)
    cm_pct = np.divide(cm, row_sums, out=np.zeros_like(cm, dtype=float), where=row_sums != 0)

    fig, ax = plt.subplots(figsize=(12, 10))
    im = ax.imshow(cm, cmap="Blues")
    ax.set_title("Matrice de confusion — CNN v3")
    ax.set_xlabel("Classe prédite")
    ax.set_ylabel("Classe réelle")
    ax.set_xticks(range(len(classes)), classes, rotation=50, ha="right")
    ax.set_yticks(range(len(classes)), classes)
    threshold = cm.max() / 2 if cm.size else 0
    for i in range(len(classes)):
        for j in range(len(classes)):
            ax.text(j, i, f"{cm[i, j]}\n{cm_pct[i, j]:.0%}",
                    ha="center", va="center",
                    color="white" if cm[i, j] > threshold else "black", fontsize=8)
    fig.colorbar(im, ax=ax, label="Nombre d'images")
    fig.tight_layout()
    fig.savefig(out_dir / "matrice_confusion_cnn_v3.png", dpi=180)
    plt.close(fig)
    return cm


def save_error_gallery(images, y_true, y_pred, probabilities, paths, classes, out_dir, max_images=48):
    wrong = np.flatnonzero(y_true != y_pred)
    csv_path = out_dir / "images_mal_classees_cnn_v3.csv"
    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(["chemin", "classe_reelle", "classe_predite",
                         "confiance_prediction", "seconde_classe", "confiance_seconde"])
        for i in wrong:
            order = np.argsort(probabilities[i])[::-1]
            second = int(order[1]) if len(order) > 1 else int(order[0])
            writer.writerow([str(paths[i]), classes[y_true[i]], classes[y_pred[i]],
                             f"{probabilities[i, y_pred[i]]:.5f}",
                             classes[second], f"{probabilities[i, second]:.5f}"])

    if len(wrong) == 0:
        return wrong

    chosen = wrong[:max_images]
    cols = 4
    rows = int(np.ceil(len(chosen) / cols))
    fig, axes = plt.subplots(rows, cols, figsize=(16, 4 * rows), squeeze=False)
    for ax in axes.flat:
        ax.axis("off")
    for ax, idx in zip(axes.flat, chosen):
        ax.imshow(np.clip(images[idx] / 255.0, 0, 1))
        ax.set_title(
            f"Réel : {classes[y_true[idx]]}\n"
            f"Prédit : {classes[y_pred[idx]]} ({probabilities[idx, y_pred[idx]]:.1%})",
            color="darkred", fontsize=9
        )
        ax.axis("off")
    fig.suptitle(f"Images mal classées — CNN v3 ({len(wrong)} erreurs)", fontsize=15)
    fig.tight_layout()
    fig.savefig(out_dir / "galerie_erreurs_cnn_v3.png", dpi=160)
    plt.close(fig)
    return wrong


def save_confusion_pairs(cm, classes, out_dir):
    pairs = []
    for i, real in enumerate(classes):
        for j, predicted in enumerate(classes):
            if i != j and cm[i, j] > 0:
                pairs.append((real, predicted, int(cm[i, j])))
    pairs.sort(key=lambda x: x[2], reverse=True)

    with (out_dir / "gestes_confondus_cnn_v3.csv").open(
        "w", newline="", encoding="utf-8-sig"
    ) as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(["geste_reel", "geste_pred_it", "nombre_erreurs"])
        writer.writerows(pairs)

    if pairs:
        top = pairs[:15]
        fig, ax = plt.subplots(figsize=(10, max(5, len(top) * 0.42)))
        ax.barh([f"{a} → {b}" for a, b, _ in top][::-1],
                [n for _, _, n in top][::-1])
        ax.set_xlabel("Nombre d'images")
        ax.set_title("Principales confusions — CNN v3")
        fig.tight_layout()
        fig.savefig(out_dir / "principales_confusions_cnn_v3.png", dpi=180)
        plt.close(fig)
    return pairs


def find_last_conv_layer(model):
    # Cherche d'abord les couches Conv2D du modèle principal.
    for layer in reversed(model.layers):
        if isinstance(layer, tf.keras.layers.Conv2D):
            return layer
    # Puis cherche dans les sous-modèles, si le CNN en contient.
    for layer in reversed(model.layers):
        if isinstance(layer, tf.keras.Model):
            found = find_last_conv_layer(layer)
            if found is not None:
                return found
    return None


def save_gradcam(model, images, y_true, y_pred, probabilities, classes, out_dir, count=12):
    conv_layer = find_last_conv_layer(model)
    if conv_layer is None:
        raise RuntimeError("Aucune couche Conv2D accessible pour Grad-CAM.")

    # La sortie de la couche convolutionnelle doit appartenir au graphe du modèle.
    grad_model = tf.keras.Model(model.inputs, [conv_layer.output, model.output])
    wrong = np.flatnonzero(y_true != y_pred)
    right = np.flatnonzero(y_true == y_pred)
    chosen = list(wrong[:count])
    if len(chosen) < count:
        chosen += list(right[:count - len(chosen)])
    if not chosen:
        return

    cols = 3
    rows = int(np.ceil(len(chosen) / cols))
    fig, axes = plt.subplots(rows, cols, figsize=(12, 4 * rows), squeeze=False)
    for ax in axes.flat:
        ax.axis("off")

    for ax, idx in zip(axes.flat, chosen):
        tensor = tf.convert_to_tensor(images[idx:idx + 1] / 255.0, dtype=tf.float32)
        with tf.GradientTape() as tape:
            conv_out, predictions = grad_model(tensor, training=False)
            score = predictions[:, int(y_pred[idx])]
        grads = tape.gradient(score, conv_out)
        if grads is None:
            raise RuntimeError("Gradients Grad-CAM indisponibles pour la couche choisie.")
        weights = tf.reduce_mean(grads, axis=(1, 2))
        heatmap = tf.reduce_sum(conv_out[0] * weights[0], axis=-1)
        heatmap = tf.maximum(heatmap, 0)
        heatmap /= tf.reduce_max(heatmap) + tf.keras.backend.epsilon()
        heatmap = tf.image.resize(heatmap[..., None], IMAGE_SIZE).numpy().squeeze()

        ax.imshow(np.clip(images[idx] / 255.0, 0, 1))
        ax.imshow(heatmap, cmap="jet", alpha=0.42)
        ax.set_title(f"Réel : {classes[y_true[idx]]}\n"
                     f"Prédit : {classes[y_pred[idx]]} "
                     f"({probabilities[idx, y_pred[idx]]:.1%})", fontsize=9)
        ax.axis("off")

    fig.suptitle(f"Grad-CAM — CNN v3 — couche {conv_layer.name}", fontsize=14)
    fig.tight_layout()
    fig.savefig(out_dir / "gradcam_cnn_v3.png", dpi=180)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description="P2 — Analyse des erreurs du CNN v3")
    parser.add_argument("--modele", required=True, type=Path)
    parser.add_argument("--test", required=True, type=Path)
    parser.add_argument("--labels", required=True, type=Path)
    parser.add_argument("--sortie", default=Path("P2_analyse_erreurs/resultats_cnn_v3"), type=Path)
    parser.add_argument("--sans-gradcam", action="store_true")
    args = parser.parse_args()

    args.sortie.mkdir(parents=True, exist_ok=True)
    classes = load_classes(args.labels)
    print("Classes (ordre du modèle) :", classes)

    model = tf.keras.models.load_model(args.modele, compile=False)
    print("Entrée du modèle :", model.input_shape)
    print("Sortie du modèle :", model.output_shape)

    if len(model.output_shape) != 2 or model.output_shape[-1] != len(classes):
        raise ValueError(
            f"Le modèle produit {model.output_shape[-1]} sorties, "
            f"mais labels.json contient {len(classes)} classes."
        )

    images, y_true, paths = load_test_set(args.test, classes)
    print(f"Images chargées : {len(images)}")

    # cnn_v3 n'a pas de couche Rescaling : il attend des pixels entre 0 et 1,
    # comme dans P4_pretraitement. « images » reste en 0-255 pour l'affichage.
    probabilities = model.predict(images / 255.0, batch_size=32, verbose=1)
    y_pred = np.argmax(probabilities, axis=1)

    accuracy = accuracy_score(y_true, y_pred)
    cm = save_confusion(y_true, y_pred, classes, args.sortie)
    wrong = save_error_gallery(images, y_true, y_pred, probabilities,
                               paths, classes, args.sortie)
    pairs = save_confusion_pairs(cm, classes, args.sortie)

    report = classification_report(
        y_true, y_pred, labels=np.arange(len(classes)),
        target_names=classes, zero_division=0
    )
    (args.sortie / "rapport_classification_cnn_v3.txt").write_text(
        f"Modèle : {args.modele}\n"
        f"Base de test : {args.test}\n"
        f"Nombre d'images : {len(images)}\n"
        f"Accuracy : {accuracy:.4f} ({accuracy:.2%})\n"
        f"Erreurs : {len(wrong)}\n\n{report}",
        encoding="utf-8"
    )

    if not args.sans_gradcam:
        try:
            save_gradcam(model, images, y_true, y_pred, probabilities,
                         classes, args.sortie)
        except Exception as exc:
            print(f"[AVERTISSEMENT Grad-CAM] {exc}")
            print("Les autres résultats P2 ont été générés.")

    print("\n=== BILAN P2 CNN v3 ===")
    print(f"Images : {len(images)} | Correctes : {len(images)-len(wrong)} "
          f"| Erreurs : {len(wrong)} | Accuracy : {accuracy:.2%}")
    print("Résultats :", args.sortie.resolve())
    if pairs:
        print("Principales confusions :", pairs[:5])


if __name__ == "__main__":
    main()
