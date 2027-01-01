from types import SimpleNamespace

import numpy as np
import pytest

from app import reconnaissance
from handvision_commun.squelette import ESSAIS, TAILLE, dessiner, trouver_mains


@pytest.mark.parametrize("essai", [(c, m, q, False) for c, m, _, _ in ESSAIS[:3] for q in range(4)])
def test_points_au_bon_endroit(essai):
    """Après réduction, marge et rotation, le point revient à sa place dans l'image d'origine."""
    image = np.zeros((480, 300, 3), np.uint8)
    image[390:411, 64:85] = (255, 0, 0)  # centre (74.5, 400.5)

    def detecter(vue):
        y, x = np.nonzero(vue[:, :, 0] > 128)
        p = SimpleNamespace(x=(x.mean() + 0.5) / vue.shape[1], y=(y.mean() + 0.5) / vue.shape[0])
        return [[p] * 21]

    assert trouver_mains(detecter, image, [essai])[0][0] == pytest.approx((74.5, 400.5), abs=2)


def test_dessin():
    main = np.random.default_rng(0).uniform(0, 500, (21, 2)).astype(np.float32)
    dessin = dessiner([main])
    assert dessin.shape == (TAILLE, TAILLE, 3) and dessin.any()
    assert np.array_equal(dessin, dessiner([main * 2 + 30]))  # ni la taille ni la place ne comptent


def test_main_et_absence_de_main(client, monkeypatch):
    from test_api import envoyer, octets
    r = client.app.state.reconnaisseur
    if r.fiche["recadrage"] != "squelette":
        pytest.skip("autre type de modèle")
    assert envoyer(client, octets()).json()["geste"] == "aucun_geste"
    main = np.random.default_rng(0).uniform(100, 300, (21, 2)).astype(np.float32)
    monkeypatch.setattr(reconnaissance, "trouver_deux_mains", lambda detecter, rgb: [main])
    j = envoyer(client, octets()).json()
    assert np.array(j["mains"]).shape == (1, 21, 2)
    assert sum(j["probabilites"].values()) == pytest.approx(1, abs=1e-3)
