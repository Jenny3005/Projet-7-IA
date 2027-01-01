"""Réduit les photos avant l'envoi sur Kaggle (2 Go -> quelques centaines de Mo).

    python reduire.py DOSSIER_DES_ZIPS SORTIE.zip

1280 pixels est la taille utilisée par entrainement.py pour chercher la main ;
l'EXIF est gardé, car la variante « redressee » en a besoin. Les originaux ne changent pas.
"""
import io
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image

COTE = 1280


def reduire(source):
    chemin_zip, nom = source
    with zipfile.ZipFile(chemin_zip) as z:
        octets = z.read(nom)
    image = Image.open(io.BytesIO(octets))
    exif = image.getexif().tobytes()
    image.draft("RGB", (COTE * 2, COTE * 2))
    image = image.convert("RGB")
    image.thumbnail((COTE, COTE), Image.LANCZOS)
    tampon = io.BytesIO()
    image.save(tampon, "JPEG", quality=90, exif=exif)
    parties = Path(nom).parts
    return "/".join(("Images_brutes", *parties[-3:])), tampon.getvalue()


def main():
    dossier, sortie = Path(sys.argv[1]), Path(sys.argv[2])
    sources = [(z, n) for z in sorted(dossier.glob("*.zip")) for n in zipfile.ZipFile(z).namelist()
               if n.lower().endswith((".jpg", ".jpeg", ".png"))]
    noms = set()
    with zipfile.ZipFile(sortie, "w", zipfile.ZIP_STORED) as z, ProcessPoolExecutor(4) as groupe:
        for nom, octets in groupe.map(reduire, sources, chunksize=8):
            if nom in noms:
                raise SystemExit(f"Deux photos portent le même nom : {nom}")
            noms.add(nom)
            z.writestr(nom, octets)
    print(f"{len(noms)} photos sur {len(sources)}, {sortie.stat().st_size / 1e6:.0f} Mo")


if __name__ == "__main__":
    main()
