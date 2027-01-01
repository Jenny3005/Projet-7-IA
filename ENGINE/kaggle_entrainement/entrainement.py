"""Étapes 1 à 3 : nettoyage, test séparé par personne, entraînement du CNN.

Exécuté sur Kaggle : envoyer.sh place shared/handvision_commun/recadrage.py avant ce
fichier, d'où l'absence d'import pour boite_mains, boite_centrale et decouper.
"""
import hashlib
import json
import subprocess
import sys
import unicodedata
import urllib.request
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

subprocess.run([sys.executable, "-m", "pip", "install", "-q", "mediapipe", "pillow-heif"], check=True)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mediapipe as mp
import pandas as pd
import pillow_heif
import tensorflow as tf
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision
from PIL import Image, ImageOps
from sklearn.metrics import ConfusionMatrixDisplay, classification_report, f1_score
from tensorflow.keras import callbacks, layers, models

pillow_heif.register_heif_opener()

ESSAI = False  # mis à True par « envoyer.sh essai » : fausses images
CLASSES = ["appel", "aucun_geste", "coeur", "corne", "deux_pouces", "main_ouverte",
           "ok", "poing", "pouce", "un_doigt", "v"]
EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".heic", ".heif"}
VARIANTES = ("origine", "redressee", "main")
NB_PLIS = 4
EPOQUES = 2 if ESSAI else 150
LOT = 32
GRAINE = 42
SORTIE = Path("/kaggle/working")
URL_MAIN = ("https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
            "hand_landmarker/float16/1/hand_landmarker.task")
tf.keras.utils.set_random_seed(GRAINE)
print("TensorFlow", tf.__version__, "| GPU :", tf.config.list_physical_devices("GPU"))


# ---------------------------------------------------------------- 1. nettoyage
def sans_accent(texte):
    texte = unicodedata.normalize("NFKD", texte)
    return "".join(c for c in texte if not unicodedata.combining(c)).strip().lower()


def creer_detecteur():
    fichier = Path("/tmp/hand_landmarker.task")
    urllib.request.urlretrieve(URL_MAIN, fichier)
    return mp_vision.HandLandmarker.create_from_options(mp_vision.HandLandmarkerOptions(
        base_options=mp_python.BaseOptions(model_asset_path=str(fichier)),
        num_hands=2, min_hand_detection_confidence=0.3, min_hand_presence_confidence=0.3))


def detecter(detecteur, rgb):
    """Mains trouvées, coordonnées relatives à l'image."""
    h, l = rgb.shape[:2]
    echelle = min(1.0, 1280 / max(h, l))
    petite = cv2.resize(rgb, (round(l * echelle), round(h * echelle)), interpolation=cv2.INTER_AREA)
    image = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(petite))
    return detecteur.detect(image).hand_landmarks


def fausses_images(racine):
    alea = np.random.default_rng(0)
    for personne in ("A", "B", "C", "D", "E"):
        for classe in CLASSES:
            dossier = racine / personne / classe
            dossier.mkdir(parents=True)
            for i in range(4):
                Image.fromarray(alea.integers(0, 255, (300, 400, 3), np.uint8)).save(dossier / f"{i}.jpg")


def preparer(racine):
    fichiers = sorted(f for f in racine.rglob("*")
                      if f.suffix.lower() in EXTENSIONS and sans_accent(f.parent.name) in CLASSES)
    if not fichiers:
        raise SystemExit(f"Aucune image <personne>/<geste>/ trouvée dans {racine}")
    empreintes = defaultdict(list)
    for f in fichiers:
        empreintes[hashlib.md5(f.read_bytes()).hexdigest()].append(f)

    detecteur = creer_detecteur()
    lignes, rejets = [], []
    images = {v: [] for v in VARIANTES}
    for copies in empreintes.values():
        f = copies[0]
        for copie in copies[1:]:
            rejets.append((str(copie), "doublon de " + str(f)))
        if len({sans_accent(c.parent.name) for c in copies}) > 1:
            rejets.append((str(f), "même image dans plusieurs gestes"))
            continue
        try:
            brute = Image.open(f)
            orientation = brute.getexif().get(274, 1)
            droite = np.array(ImageOps.exif_transpose(brute).convert("RGB"))
            brute = np.array(brute.convert("RGB"))
        except Exception as erreur:
            rejets.append((str(f), f"illisible : {erreur}"))
            continue
        h, l = droite.shape[:2]
        mains = detecter(detecteur, droite)
        centre = boite_centrale(l, h)
        images["origine"].append(decouper(brute, boite_centrale(brute.shape[1], brute.shape[0])))
        images["redressee"].append(decouper(droite, centre))
        images["main"].append(decouper(droite, boite_mains(mains, l, h) or centre))
        gris = cv2.cvtColor(images["main"][-1], cv2.COLOR_RGB2GRAY)
        lignes.append(dict(fichier=str(f.relative_to(racine)), geste=sans_accent(f.parent.name),
                           personne=sans_accent(f.parent.parent.name), nb_mains=len(mains),
                           exif_tournee=orientation not in (0, 1),
                           nettete=round(float(cv2.Laplacian(gris, cv2.CV_64F).var()), 1)))
    detecteur.close()
    base = pd.DataFrame(lignes)
    pd.DataFrame(rejets, columns=["fichier", "raison"]).to_csv(SORTIE / "images_rejetees.csv", index=False)
    return base, {v: np.stack(x) for v, x in images.items()}


def enregistrer_base(base, images):
    """Images recadrées + planches, pour vérifier les étiquettes à l'oeil."""
    with zipfile.ZipFile(SORTIE / "base_128.zip", "w") as z:
        for i, ligne in base.iterrows():
            ok, jpg = cv2.imencode(".jpg", images[i][:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 95])
            z.writestr(f"{ligne.personne}/{ligne.geste}/{i:05d}.jpg", jpg.tobytes())
    (SORTIE / "planches").mkdir(exist_ok=True)
    for geste in CLASSES:
        ids = base.index[base.geste == geste]
        if len(ids) == 0:
            continue
        colonnes = 16
        planche = np.full((-(-len(ids) // colonnes) * 128, colonnes * 128, 3), 255, np.uint8)
        for k, i in enumerate(ids):
            y, x = k // colonnes * 128, k % colonnes * 128
            planche[y:y + 128, x:x + 128] = images[i]
            cv2.putText(planche, str(i), (x + 3, y + 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 0, 0), 1)
        Image.fromarray(planche).save(SORTIE / "planches" / f"{geste}.jpg", quality=85)


# ------------------------------------------------- 2. séparation par personne
def faire_plis(base):
    """Chaque personne est dans un seul pli ; plis équilibrés en nombre d'images."""
    effectifs = base.personne.value_counts()
    nb = min(NB_PLIS, len(effectifs))
    if nb < 3:
        raise SystemExit("Il faut au moins 3 personnes pour séparer train, val et test.")
    plis, tailles = {}, [0] * nb
    for personne, n in effectifs.items():
        k = int(np.argmin(tailles))
        plis[personne] = k
        tailles[k] += n
    return base.personne.map(plis).to_numpy(), plis, nb


# ------------------------------------------------------------ 3. entraînement
geometrie = tf.keras.Sequential([
    layers.RandomRotation(0.06, fill_mode="nearest"),
    layers.RandomTranslation(0.1, 0.1, fill_mode="nearest"),
    layers.RandomZoom((-0.2, 0.2), fill_mode="nearest"),
])  # pas de retournement horizontal


def augmenter(x, y):
    x = geometrie(x, training=True)
    n = tf.shape(x)[0]
    moyenne = tf.reduce_mean(x, axis=(1, 2, 3), keepdims=True)
    x = (x - moyenne) * tf.random.uniform((n, 1, 1, 1), 0.7, 1.3) + moyenne  # contraste
    x = x * tf.random.uniform((n, 1, 1, 1), 0.35, 1.25)                      # lumière
    x = x + tf.random.normal(tf.shape(x)) * tf.random.uniform((n, 1, 1, 1), 0.0, 0.1)  # bruit
    return tf.clip_by_value(x, 0.0, 1.0), y


def jeu(x, y, entrainement=False):
    ds = tf.data.Dataset.from_tensor_slices((x.astype(np.float32) / 255.0, y))
    if entrainement:
        ds = ds.shuffle(len(x), seed=GRAINE).batch(LOT).map(augmenter, tf.data.AUTOTUNE)
    else:
        ds = ds.batch(LOT)
    return ds.prefetch(tf.data.AUTOTUNE)


def construire_cnn():
    """Même architecture que P5 (cnn_v3), entrée entre 0 et 1."""
    x = entree = layers.Input((128, 128, 3))
    for filtres in (32, 64, 128, 256):
        x = layers.Conv2D(filtres, 3, padding="same", use_bias=False)(x)
        x = layers.BatchNormalization()(x)
        x = layers.ReLU()(x)
        x = layers.MaxPooling2D()(x)
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dropout(0.4)(x)
    modele = models.Model(entree, layers.Dense(len(CLASSES), activation="softmax")(x))
    modele.compile(tf.keras.optimizers.Adam(1e-3), loss="sparse_categorical_crossentropy", metrics=["accuracy"])
    return modele


def entrainer(x, y, train, val):
    tf.keras.backend.clear_session()
    tf.keras.utils.set_random_seed(GRAINE)
    modele = construire_cnn()
    h = modele.fit(jeu(x[train], y[train], True), validation_data=jeu(x[val], y[val]),
                   epochs=EPOQUES, verbose=0, callbacks=[
                       callbacks.EarlyStopping("val_loss", patience=25, restore_best_weights=True),
                       callbacks.ReduceLROnPlateau("val_loss", patience=10, factor=0.5, min_lr=1e-5)])
    return modele, h.history


def evaluer(base, images, y, pli, nb):
    resume, details = [], {}
    for variante in VARIANTES:
        x, predit = images[variante], np.zeros(len(y), int)
        for k in range(nb):
            test, val = pli == k, pli == (k + 1) % nb
            modele, h = entrainer(x, y, ~(test | val), val)
            predit[test] = modele.predict(x[test].astype(np.float32) / 255.0, verbose=0).argmax(1)
            print(f"{variante:10s} pli {k + 1}/{nb} : {(predit[test] == y[test]).mean():.1%} "
                  f"sur {test.sum()} images ({len(h['loss'])} époques)", flush=True)
        juste = predit == y
        par_pli = [juste[pli == k].mean() for k in range(nb)]
        vue = (base.nb_mains > 0).to_numpy()
        resume.append(dict(variante=variante, precision=juste.mean(), ecart_type_plis=np.std(par_pli),
                           f1_macro=f1_score(y, predit, average="macro"),
                           precision_main_detectee=juste[vue].mean() if vue.any() else np.nan))
        details[variante] = predit
    return pd.DataFrame(resume), details


def main():
    if ESSAI:
        racine = Path("/tmp/fausses_images")
        fausses_images(racine)
        photo = "/tmp/mains.jpg"
        urllib.request.urlretrieve(
            "https://storage.googleapis.com/mediapipe-tasks/hand_landmarker/woman_hands.jpg", photo)
        rgb = np.array(Image.open(photo).convert("RGB"))
        mains = detecter(creer_detecteur(), rgb)
        boite = boite_mains(mains, rgb.shape[1], rgb.shape[0])
        print("Vérification MediaPipe :", len(mains), "mains, boîte", boite, decouper(rgb, boite).shape)
        assert len(mains) == 2
    else:
        racine = Path("/kaggle/input")
    base, images = preparer(racine)
    y = base.geste.map(CLASSES.index).to_numpy()
    pli, plis, nb = faire_plis(base)
    base["pli"] = pli
    base.to_csv(SORTIE / "base.csv")
    enregistrer_base(base, images["main"])
    print("\nImages gardées :", len(base), "| photos tournées (EXIF) :", int(base.exif_tournee.sum()))
    print(pd.crosstab(base.personne, base.geste).to_string())
    print("\nPart d'images où la main est détectée :")
    print((base.nb_mains > 0).groupby(base.geste).mean().round(2).to_string())
    print("\nPlis :", plis, "\n")

    resume, details = evaluer(base, images, y, pli, nb)
    resume.to_csv(SORTIE / "comparaison.csv", index=False)
    print("\n", resume.round(3).to_string(index=False))
    predit = details["main"]
    rapport = classification_report(y, predit, labels=range(len(CLASSES)), target_names=CLASSES, zero_division=0)
    (SORTIE / "rapport_classification.txt").write_text(
        "CNN + main recadrée, validation croisée par personne\n\n" + rapport, encoding="utf-8")
    print("\n" + rapport)
    print("Précision par personne jamais vue :")
    print(pd.Series(predit == y).groupby(base.personne).mean().round(3).to_string())
    fig, ax = plt.subplots(figsize=(10, 9))
    ConfusionMatrixDisplay.from_predictions(y, predit, labels=range(len(CLASSES)), display_labels=CLASSES,
                                            xticks_rotation=45, cmap="Blues", ax=ax)
    fig.tight_layout()
    fig.savefig(SORTIE / "matrice_confusion.png", dpi=150)

    # Modèle pour l'application : seul le pli 0 sert à l'arrêt anticipé.
    # Son score honnête est celui de la validation croisée ci-dessus.
    modele, h = entrainer(images["main"], y, pli != 0, pli == 0)
    modele.save(SORTIE / "cnn_v4.keras")
    (SORTIE / "labels.json").write_text(json.dumps(CLASSES, indent=4), encoding="utf-8")
    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    for ax, cle in zip(axes, ("loss", "accuracy")):
        ax.plot(h[cle], label="entraînement")
        ax.plot(h["val_" + cle], label="validation")
        ax.set(title=cle, xlabel="époque")
        ax.legend()
    fig.savefig(SORTIE / "courbes.png", dpi=120, bbox_inches="tight")
    print("\nTerminé :", sorted(p.name for p in SORTIE.iterdir()))


main()
