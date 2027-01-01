"""Prépare les deux archives publiques de la base. Les photos d'origine ne changent pas.

    python preparer.py Images_brutes.zip base.csv POINTS.json blaze_face_short_range.tflite SORTIE/

- handvision-photos.zip : photos redressées, sans métadonnées (ni GPS, ni date, ni appareil), prénoms
  remplacés par P1 à P9. Le fond est flouté, pas la main, dans la série prise à la
  webcam (visage) et dans les photos qui montrent un écran ou un portrait.
- handvision-squelettes.zip : les dessins 128 x 128 donnés au CNN et les 21 points de chaque main.
Le dossier d'images d'illustration, d'origine inconnue, n'est pas redistribué en photos.
"""
import csv
import io
import json
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "shared"))
from handvision_commun.squelette import DOIGTS, PAUME, dessiner  # noqa: E402

SANS_PHOTOS = "caleb"  # images d'illustration
PREFIXE = "handvision-images-brutes/"
WEBCAM = "lionel"  # seule série où un visage apparaît (contrôle visuel de toutes les photos)
# Lignes de base.csv où l'on voit un écran d'ordinateur (messages, fichiers) ou un portrait encadré.
FOND_PRIVE = {506, 509, 511, 609, 666, 667, 693, 728, 729, 1434}


def demarrer(chemin_zip, modele_visage):
    global archive, visages, mp
    import mediapipe as mp
    from mediapipe.tasks import python as mp_python
    from mediapipe.tasks.python import vision
    archive = zipfile.ZipFile(chemin_zip)
    visages = vision.FaceDetector.create_from_options(vision.FaceDetectorOptions(
        base_options=mp_python.BaseOptions(model_asset_path=modele_visage), min_detection_confidence=0.3))


def zone_mains(forme, mains):
    """Masque large autour des mains, qui restent nettes."""
    protege = np.zeros(forme, np.uint8)
    for m in mains:
        m = np.array(m, np.float32)
        ep = max(int(np.ptp(m, axis=0).max() * 0.17), 3)
        for d in [doigt for doigt, _ in DOIGTS] + [PAUME]:
            cv2.polylines(protege, [m[list(d)].astype(np.int32)], False, 255, ep)
        cv2.fillConvexPoly(protege, cv2.convexHull(m[[0, 1, 5, 9, 13, 17]].astype(np.int32)), 255)
    return protege


def flouter(rgb, mains):
    """Série prise à la webcam ou fond privé : tout est flouté sauf les mains. Sans main, seul le visage l'est."""
    h, l = rgb.shape[:2]
    masque = np.zeros((h, l), np.uint8)
    if mains:
        masque[zone_mains((h, l), mains) == 0] = 255
    else:
        vue = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb))
        for d in visages.detect(vue).detections:
            b = d.bounding_box
            centre = (int(b.origin_x + b.width / 2), int(b.origin_y + b.height * 0.4))
            cv2.ellipse(masque, centre, (int(b.width * 0.8), int(b.height * 1.0)), 0, 0, 360, 255, -1)
    return appliquer(rgb, masque)


def appliquer(rgb, masque):
    h, l = rgb.shape[:2]
    petit = cv2.resize(rgb, (max(l // 50, 1), max(h // 50, 1)), interpolation=cv2.INTER_AREA)
    flou = cv2.GaussianBlur(cv2.resize(petit, (l, h), interpolation=cv2.INTER_LINEAR), (0, 0), 8)
    return np.where(masque[..., None] > 0, flou, rgb)


def traiter(tache):
    nom, mains, prive = tache
    rgb = np.array(ImageOps.exif_transpose(Image.open(io.BytesIO(archive.read(nom)))).convert("RGB"))
    if prive:
        rgb = flouter(rgb, mains)
    tampon = io.BytesIO()
    Image.fromarray(rgb).save(tampon, "JPEG", quality=85, optimize=True)  # sans EXIF
    return tampon.getvalue()


LISEZMOI = """Base HandVision AI - groupe 17, Master 1, IFRI (Université d'Abomey-Calavi), 2026-2027

11 classes : 10 gestes de la main et « aucun_geste ».
images.csv donne pour chaque image : geste, personne (P1 à P9), pli du test, nombre de mains trouvées
et, quand il y en a une, le chemin de la photo et du squelette.

handvision-photos.zip      {photos} photos, côté maximal 1280 pixels
handvision-squelettes.zip  {squelettes} dessins 128 x 128 donnés au CNN, et points.csv (21 points par main,
                           en pixels de la photo redressée)

Le modèle a été entraîné et testé sur {total} images. {manque} images d'illustration (P{anon}), d'origine
inconnue, ne sont pas redistribuées en photos ; leurs squelettes sont fournis.
Protection des personnes : métadonnées retirées (position GPS, date, appareil), prénoms remplacés, fond flouté
quand il montre un visage ou un écran (toute la série P{web}, prise à la webcam, et quelques autres photos). Usage pédagogique ; ne pas chercher à identifier les personnes.
"""


def main():
    photos, fichier_base, fichier_points, modele_visage, sortie = sys.argv[1:]
    sortie = Path(sortie)
    sortie.mkdir(parents=True, exist_ok=True)
    with open(fichier_base, encoding="utf-8") as f:
        base = list(csv.DictReader(f))
    points = json.loads(Path(fichier_points).read_text())
    assert [b["fichier"].split(PREFIXE)[1] for b in base] == [p[0] for p in points]
    code = {p: f"P{i + 1}" for i, p in enumerate(sorted({b["personne"] for b in base}))}
    compte, lignes, lignes_points, taches, zs = {}, [], [], [], []
    for i, (b, (nom, _, _, mains, _)) in enumerate(zip(base, points)):
        cle = (code[b["personne"]], b["geste"])
        compte[cle] = compte.get(cle, 0) + 1
        chemin = f"{cle[0]}/{cle[1]}/{compte[cle]:03d}"
        photo = b["personne"] != SANS_PHOTOS
        lignes.append([chemin, b["geste"], cle[0], int(b["pli"]) + 1, len(mains),
                       f"photos/{chemin}.jpg" if photo else "", f"squelettes/{chemin}.png" if mains else ""])
        if photo:
            taches.append((chemin, nom, mains, b["personne"] == WEBCAM or i in FOND_PRIVE))
        for k, m in enumerate(mains):
            lignes_points += [[chemin, k, j, *p] for j, p in enumerate(m)]
        if mains:
            dessin = dessiner([np.array(m, np.float32) for m in mains])
            zs.append((f"squelettes/{chemin}.png", cv2.imencode(".png", dessin[..., ::-1])[1].tobytes()))

    def texte(entete, contenu):
        t = io.StringIO()
        w = csv.writer(t, lineterminator="\n")
        w.writerow(entete)
        w.writerows(contenu)
        return t.getvalue()

    images = texte(["image", "geste", "personne", "pli", "mains_trouvees", "photo", "squelette"], lignes)
    lisez = LISEZMOI.format(photos=len(taches), squelettes=len(zs), total=len(base),
                            manque=len(base) - len(taches), anon=code[SANS_PHOTOS][1:], web=code[WEBCAM][1:])
    with zipfile.ZipFile(sortie / "handvision-squelettes.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("LISEZMOI.txt", lisez)
        z.writestr("images.csv", images)
        z.writestr("points.csv", texte(["image", "main", "point", "x", "y"], lignes_points))
        for nom, octets in zs:
            z.writestr(nom, octets)
    with zipfile.ZipFile(sortie / "handvision-photos.zip", "w", zipfile.ZIP_STORED) as z, ProcessPoolExecutor(
            4, initializer=demarrer, initargs=(photos, modele_visage)) as groupe:
        z.writestr("LISEZMOI.txt", lisez)
        z.writestr("images.csv", images)
        for (chemin, *_), octets in zip(taches, groupe.map(traiter, [t[1:] for t in taches], chunksize=8)):
            z.writestr(f"photos/{chemin}.jpg", octets)
    for f in sorted(sortie.glob("*.zip")):
        print(f.name, f.stat().st_size // 1_000_000, "Mo")
    print(len(taches), "photos,", len(zs), "squelettes")


if __name__ == "__main__":
    main()
