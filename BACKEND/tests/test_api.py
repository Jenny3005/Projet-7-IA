import io

import numpy as np
import pytest
from PIL import Image

from app.reconnaissance import COTE_MAX, ImageRefusee, lire_image


def octets(largeur=640, hauteur=480, format="JPEG", **options):
    pixels = np.random.default_rng(0).integers(0, 255, (hauteur, largeur, 3), np.uint8)
    tampon = io.BytesIO()
    Image.fromarray(pixels).save(tampon, format, **options)
    return tampon.getvalue()


def envoyer(client, contenu):
    return client.post("/api/predire", files={"image": ("i.jpg", contenu, "image/jpeg")})


def test_sante_et_modele(client):
    assert client.get("/api/health").json()["ok"] is True
    fiche = client.get("/api/modele").json()
    assert {g["id"] for g in client.get("/api/gestes").json()} == set(fiche["classes"])


def test_prediction(client):
    r = envoyer(client, octets())
    assert r.status_code == 200
    j = r.json()
    assert sum(j["probabilites"].values()) == pytest.approx(1, abs=1e-3)
    assert j["confiance"] == max(j["probabilites"].values()) == j["probabilites"][j["geste"]]
    assert j["mains"] == []  # du bruit : aucune main


def test_fichier_illisible(client):
    assert envoyer(client, b"pas une image").status_code == 422
    assert envoyer(client, octets()[:5000]).status_code == 422  # JPEG coupé


def test_fichier_trop_lourd(client):
    assert envoyer(client, b"0" * 2_000_001).status_code == 413


def test_cors(client):
    def origine(o):
        return client.get("/api/health", headers={"Origin": o}).headers.get("access-control-allow-origin")
    assert origine("https://demo.test") == "https://demo.test"
    assert origine("https://ailleurs.test") is None


def test_exif_redresse():
    exif = Image.Exif()
    exif[274] = 6  # photo de téléphone stockée couchée
    assert lire_image(octets(400, 200, exif=exif)).shape == (400, 200, 3)


def test_image_reduite():
    assert max(lire_image(octets(3000, 1500)).shape) <= COTE_MAX


def test_format_refuse():
    with pytest.raises(ImageRefusee):
        lire_image(octets(50, 50, "BMP"))
