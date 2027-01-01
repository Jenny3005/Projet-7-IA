"""Dessin du squelette de la main (21 points de MediaPipe), partagé par l'entraînement et le BACKEND.

Le CNN ne voit que ce dessin : ni décor, ni lumière, ni couleur de peau.
"""
import cv2
import numpy as np

TAILLE = 128
# Une couleur par doigt, pour que le CNN les distingue.
DOIGTS = [
    ((0, 1, 2, 3, 4), (255, 80, 80)),
    ((0, 5, 6, 7, 8), (80, 255, 80)),
    ((0, 9, 10, 11, 12), (80, 140, 255)),
    ((0, 13, 14, 15, 16), (255, 255, 80)),
    ((0, 17, 18, 19, 20), (255, 80, 255)),
]
PAUME = (5, 9, 13, 17)
# (côté en pixels, marge, quarts de tour, éclaircir), du plus courant au plus rare. Mesuré sur les
# photos du groupe : réduire et éclaircir aide MediaPipe sur les gros plans et les photos sombres.
ESSAIS = [
    (640, 0.0, 0, False), (320, 0.5, 0, True), (200, 0.0, 0, True), (200, 0.0, 0, False),
    (320, 0.25, 0, False), (320, 0.1, 3, True), (320, 0.0, 0, True),
]
CLARTE = np.uint8(255 * (np.arange(256) / 255) ** 0.55)


def trouver_mains(detecter, rgb, essais=ESSAIS):
    """Points (x, y) en pixels de `rgb`, un tableau (21, 2) par main ; [] si rien n'est trouvé.

    `detecter` reçoit une image RGB et renvoie les mains de MediaPipe (coordonnées de 0 à 1).
    """
    for essai in essais:
        mains = _essayer(detecter, rgb, *essai)
        if mains:
            return mains
    return []


def trouver_deux_mains(detecter, rgb, essais=ESSAIS):
    """Comme trouver_mains, mais avec un essai de plus s'il n'y a qu'une main (coeur, deux_pouces)."""
    mains = trouver_mains(detecter, rgb, essais)
    if len(mains) == 1:
        autres = _essayer(detecter, rgb, *ESSAIS[1])
        if len(autres) == 2 and _distinctes(*autres):
            return autres
    return mains


def _distinctes(a, b):
    """Faux si MediaPipe a trouvé deux fois la même main."""
    taille = max(np.ptp(a, axis=0).max(), np.ptp(b, axis=0).max())
    return np.linalg.norm(a.mean(0) - b.mean(0)) > 0.3 * taille


def _essayer(detecter, rgb, cote, marge, quarts, eclaircir):
    h, l = rgb.shape[:2]
    echelle = min(1.0, cote / max(h, l))
    vue = cv2.resize(rgb, (round(l * echelle), round(h * echelle)), interpolation=cv2.INTER_AREA)
    hp, lp = vue.shape[:2]
    if eclaircir:
        vue = CLARTE[vue]
    m = int(marge * max(hp, lp))
    vue = cv2.copyMakeBorder(vue, m, m, m, m, cv2.BORDER_REPLICATE)
    hv, lv = vue.shape[:2]
    resultat = []
    for main in detecter(np.ascontiguousarray(np.rot90(vue, quarts))):
        x, y = np.array([[q.x, q.y] for q in main], np.float32).T
        # Annule la rotation (sens inverse des aiguilles d'une montre) en coordonnées de 0 à 1.
        x, y = [(x, y), (1 - y, x), (1 - x, 1 - y), (y, 1 - x)][quarts]
        resultat.append(np.stack([(x * lv - m) / lp * l, (y * hv - m) / hp * h], axis=1))
    return resultat


def cadre(mains, marge=0.12):
    """Carré (x, y, côté) qui contient toutes les mains : c'est la zone dessinée."""
    points = np.concatenate(mains)
    bas, haut = points.min(0), points.max(0)
    cote = max(float((haut - bas).max()), 1.0) * (1 + 2 * marge)
    x, y = (bas + haut) / 2 - cote / 2
    return float(x), float(y), cote


def dessiner(mains, taille=TAILLE, marge=0.12):
    """Squelette centré sur fond noir, RGB 0-255. Toutes les mains gardent leur position relative."""
    image = np.zeros((taille, taille, 3), np.uint8)
    x, y, cote = cadre(mains, marge)
    origine = np.array([x, y])
    fixe = 16  # précision au 1/16 de pixel
    for main in mains:
        p = np.round((main - origine) / cote * taille * fixe).astype(int)
        for i, j in zip(PAUME, PAUME[1:]):
            cv2.line(image, tuple(map(int, p[i])), tuple(map(int, p[j])), (200, 200, 200), 2, cv2.LINE_AA, 4)
        for doigt, couleur in DOIGTS:
            for i, j in zip(doigt, doigt[1:]):
                cv2.line(image, tuple(map(int, p[i])), tuple(map(int, p[j])), couleur, 2, cv2.LINE_AA, 4)
    return image
