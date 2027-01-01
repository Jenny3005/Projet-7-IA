import os
import sys
from pathlib import Path

import pytest

os.environ["CORS_ORIGINS"] = "https://demo.test"
os.environ["COLLECTE_DOSSIER"] = ""
os.environ["TAILLE_MAX_OCTETS"] = "2000000"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@pytest.fixture(scope="session")
def client():
    from fastapi.testclient import TestClient

    from app.main import app
    with TestClient(app) as c:
        yield c
