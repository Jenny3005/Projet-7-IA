"""Image -> mains (MediaPipe) -> squelette ou recadrage -> CNN (ONNX). Aucune image n'est enregistrée."""
import io
import json
import threading
import time

import mediapipe as mp
import numpy as np
import onnxruntime
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision
from PIL import Image, ImageOps, UnidentifiedImageError

from handvision_commun import DOSSIER_SHARED
from handvision_commun.recadrage import boite_centrale, boite_mains, decouper, vers_entree
from handvision_commun.squelette import cadre, dessiner, trouver_deux_mains

COTE_MAX = 1280  # au-delà, MediaPipe n'y gagne rien
PIXELS_MAX = 50_000_000
FORMATS = ("JPEG", "PNG", "WEBP")


class ImageRefusee(ValueError):
    """Fichier illisible, trop grand ou d'un format non accepté."""


class ServeurOccupe(RuntimeError):
    """Trop d'images en attente."""


def lire_image(octets: bytes) -> np.ndarray:
    """Octets -> RGB, redressée selon l'EXIF (les téléphones stockent souvent la photo couchée)."""
    try:
        image = Image.open(io.BytesIO(octets), formats=FORMATS)
        if image.width * image.height > PIXELS_MAX:
            raise ImageRefusee("image trop grande")
        image.draft("RGB", (COTE_MAX, COTE_MAX))  # décodage JPEG réduit : plus rapide
        image = ImageOps.exif_transpose(image).convert("RGB")
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError,
            Image.DecompressionBombError) as e:
        if isinstance(e, ImageRefusee):
            raise
        raise ImageRefusee("image illisible (formats acceptés : JPEG, PNG, WebP)") from e
    image.thumbnail((COTE_MAX, COTE_MAX))
    return np.ascontiguousarray(image)


class Reconnaisseur:
    def __init__(self, config):
        self.fiche = json.loads((config.dossier_modele / "modele.json").read_text(encoding="utf-8"))
        self.classes = self.fiche["classes"]
        gestes = json.loads((DOSSIER_SHARED / "gestes.json").read_text(encoding="utf-8"))
        if {g["id"] for g in gestes} != set(self.classes):
            raise RuntimeError("shared/gestes.json et modele.json n'ont pas les mêmes classes")
        if self.fiche["recadrage"] not in ("centre", "main", "squelette"):
            raise RuntimeError(f"recadrage inconnu : {self.fiche['recadrage']}")
        self.gestes = gestes

        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = 1  # serveur partagé
        self.cnn = onnxruntime.InferenceSession(
            str(config.dossier_modele / "handvision.onnx"), options, providers=["CPUExecutionProvider"])
        if self.cnn.get_outputs()[0].shape[-1] != len(self.classes):
            raise RuntimeError("le modèle et modele.json n'ont pas le même nombre de classes")

        # Mêmes seuils que ENGINE/kaggle_entrainement/entrainement.py.
        self.detecteur = mp_vision.HandLandmarker.create_from_options(mp_vision.HandLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=str(config.detecteur_main)),
            num_hands=2, min_hand_detection_confidence=0.3, min_hand_presence_confidence=0.3))
        self.verrou = threading.Lock()

    def fermer(self):
        self.detecteur.close()

    def _detecter(self, rgb):
        return self.detecteur.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)).hand_landmarks

    def _par_photo(self, rgb):
        """Le CNN reçoit un carré de la photo."""
        h, l = rgb.shape[:2]
        mains = self._detecter(rgb)
        boite = boite_mains(mains, l, h) if self.fiche["recadrage"] == "main" else None
        boite = boite or boite_centrale(l, h)
        probas = self.cnn.run(None, {"image": vers_entree(decouper(rgb, boite))})[0][0]
        return [[(p.x, p.y) for p in main] for main in mains], boite, probas

    def _par_squelette(self, rgb):
        """Le CNN reçoit le dessin des mains, comme dans entrainement_squelette.py."""
        h, l = rgb.shape[:2]
        mains = trouver_deux_mains(self._detecter, rgb)
        if not mains:  # même règle que pendant le test du modèle
            return [], boite_centrale(l, h), np.eye(len(self.classes))[self.classes.index("aucun_geste")]
        dessins = [dessiner(mains), dessiner([m * (-1, 1) for m in mains])]  # et son miroir
        entree = np.stack(dessins).astype(np.float32) / 255.0
        probas = self.cnn.run(None, {"image": entree})[0].mean(axis=0)
        return [m / (l, h) for m in mains], cadre(mains), probas

    def predire(self, octets: bytes) -> dict:
        rgb = lire_image(octets)
        h, l = rgb.shape[:2]
        # MediaPipe n'accepte pas deux appels en même temps.
        if not self.verrou.acquire(timeout=3):
            raise ServeurOccupe("serveur occupé, réessayer")
        try:
            debut = time.perf_counter()
            if self.fiche["recadrage"] == "squelette":
                mains, boite, probas = self._par_squelette(rgb)
            else:
                mains, boite, probas = self._par_photo(rgb)
            duree = time.perf_counter() - debut
        finally:
            self.verrou.release()

        meilleur = int(np.argmax(probas))
        x, y, cote = boite
        return {
            "geste": self.classes[meilleur],
            "confiance": float(probas[meilleur]),
            "probabilites": {c: float(p) for c, p in zip(self.classes, probas)},
            # Coordonnées entre 0 et 1, pour les dessiner à n'importe quelle taille.
            "mains": [[[round(float(a), 4), round(float(b), 4)] for a, b in main] for main in mains],
            "boite": {"x": x / l, "y": y / h, "largeur": cote / l, "hauteur": cote / h},
            "duree_ms": round(duree * 1000, 1),
        }
