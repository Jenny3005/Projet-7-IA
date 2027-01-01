import pytest
from test_api import octets

ENTETES = {"X-Collecte": "1"}


@pytest.fixture
def dossier(client, tmp_path, monkeypatch):
    monkeypatch.setattr(client.app.state.config, "dossier_collecte", tmp_path)
    return tmp_path


def envoyer(client, chemin="Lionel/poing", contenu=None, entetes=ENTETES):
    return client.post(f"/api/collecte/{chemin}", headers=entetes,
                       files={"image": ("i.jpg", contenu or octets(), "image/jpeg")})


def test_eteinte_par_defaut(client):
    assert client.get("/api/health").json()["collecte"] is False
    assert client.get("/api/collecte/Lionel").status_code == 404
    assert envoyer(client).status_code == 404


def test_cycle_complet(client, dossier):
    contenu = octets()
    nom = envoyer(client, contenu=contenu).json()["nom"]
    assert (dossier / "Lionel" / "poing" / nom).read_bytes() == contenu  # original intact
    assert client.get("/api/collecte/Lionel").json()["photos"]["poing"] == [nom]
    assert client.get(f"/api/collecte/Lionel/poing/{nom}").content == contenu
    assert client.delete(f"/api/collecte/Lionel/poing/{nom}", headers=ENTETES).status_code == 204
    assert client.get("/api/collecte/Lionel").json()["photos"]["poing"] == []
    assert (dossier / ".corbeille" / nom).exists()


def test_refus(client, dossier):
    assert envoyer(client, entetes={}).status_code == 403
    assert envoyer(client, "Lionel/inconnu").status_code == 404
    assert envoyer(client, "..%2F..%2Ftmp/poing").status_code in (404, 422)
    assert envoyer(client, contenu=b"pas une image").status_code == 422
    assert client.get("/api/collecte/Lionel/poing/..%2F..%2Fsecret.jpg").status_code == 404
    assert list(dossier.iterdir()) == []
