"""Recadrage sur la main, partagé par l'entraînement (Kaggle) et l'application.

Les deux doivent utiliser exactement ces fonctions : un recadrage différent
entre l'entraînement et la webcam fait chuter la précision.
"""
import cv2
import numpy as np

TAILLE_ENTREE = 128
MARGE = 0.25  # marge ajoutée autour de la main, en part du côté de la boîte


def boite_mains(mains, largeur, hauteur, marge=MARGE):
    """Carré (x, y, côté) contenant toutes les mains, ou None sans main.

    Toutes les mains sont incluses car « coeur » et « deux_pouces » en ont deux.
    """
    if not mains:
        return None
    xs = [p.x * largeur for main in mains for p in main]
    ys = [p.y * hauteur for main in mains for p in main]
    cote = max(max(xs) - min(xs), max(ys) - min(ys)) * (1 + 2 * marge)
    cote = max(int(round(cote)), 2)
    x = int(round((min(xs) + max(xs)) / 2 - cote / 2))
    y = int(round((min(ys) + max(ys)) / 2 - cote / 2))
    return x, y, cote


def boite_centrale(largeur, hauteur):
    cote = min(largeur, hauteur)
    return (largeur - cote) // 2, (hauteur - cote) // 2, cote


def decouper(image, boite, taille=TAILLE_ENTREE):
    """Découpe le carré (bords dupliqués s'il dépasse) et le réduit."""
    x, y, cote = boite
    h, l = image.shape[:2]
    x1, y1, x2, y2 = max(x, 0), max(y, 0), min(x + cote, l), min(y + cote, h)
    zone = image[y1:y2, x1:x2]
    zone = cv2.copyMakeBorder(
        zone, y1 - y, y + cote - y2, x1 - x, x + cote - x2, cv2.BORDER_REPLICATE
    )
    interpolation = cv2.INTER_AREA if cote > taille else cv2.INTER_LINEAR
    return cv2.resize(zone, (taille, taille), interpolation=interpolation)


def vers_entree(zone_rgb):
    """Image RGB 0-255 -> lot (1, 128, 128, 3) entre 0 et 1."""
    return np.expand_dims(zone_rgb.astype(np.float32) / 255.0, axis=0)
