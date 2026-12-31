
from pathlib import Path
import random
import shutil

# Chemin des images brutes
SOURCE = Path(
    r"C:\Users\PC\Downloads\Images_brutes-20261230T223546Z-1-001\Images_brutes"
)

# Dossier de destination : à adapter au dossier de ton projet
DESTINATION = Path("Base_nettoyee")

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
    "v"
]

EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp"}

random.seed(42)


def image_valide(chemin):
    """Vérifie qu'une image peut être ouverte."""
    try:
        from PIL import Image

        with Image.open(chemin) as img:
            img.verify()

        return True

    except Exception:
        return False


def preparer_dataset():

    if not SOURCE.exists():
        print("Erreur : dossier Images_brutes introuvable.")
        return

    if DESTINATION.exists():
        print("Le dossier Base_nettoyee existe déjà.")
        print("Renomme-le ou sauvegarde-le avant de continuer.")
        return

    # Collecter les images de tous les membres
    images_par_classe = {classe: [] for classe in CLASSES}

    membres = [
        dossier for dossier in SOURCE.iterdir()
        if dossier.is_dir()
    ]

    print(f"{len(membres)} membres détectés.")

    for membre in membres:

        print(f"\nLecture du dossier : {membre.name}")

        for classe in CLASSES:

            dossier_geste = membre / classe

            if not dossier_geste.exists():
                print(f"  Dossier absent : {classe}")
                continue

            for image in dossier_geste.iterdir():

                if image.is_file() and image.suffix.lower() in EXTENSIONS:

                    if image_valide(image):
                        images_par_classe[classe].append(image)
                    else:
                        print(f"  Image illisible ignorée : {image.name}")

    # Répartition 70 / 15 / 15
    for classe, images in images_par_classe.items():

        random.shuffle(images)

        total = len(images)

        nb_train = int(total * 0.70)
        nb_val = int(total * 0.15)

        repartition = {
            "train": images[:nb_train],
            "val": images[nb_train:nb_train + nb_val],
            "test": images[nb_train + nb_val:]
        }

        for ensemble, liste in repartition.items():

            dossier_destination = DESTINATION / ensemble / classe
            dossier_destination.mkdir(parents=True, exist_ok=True)

            for numero, image in enumerate(liste):
                # Nom unique pour éviter les collisions entre membres
                nouveau_nom = f"{numero}_{image.parent.parent.name}_{image.name}"

                shutil.copy2(
                    image,
                    dossier_destination / nouveau_nom
                )

        print(
            f"{classe} : {total} images | "
            f"Train : {len(repartition['train'])} | "
            f"Val : {len(repartition['val'])} | "
            f"Test : {len(repartition['test'])}"
        )

    print("\nDataset créé avec succès !")


if __name__ == "__main__":
    preparer_dataset()
