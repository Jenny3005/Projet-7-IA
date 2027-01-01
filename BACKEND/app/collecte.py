"""Prise de photos pour la base d'entraînement, sur son propre PC uniquement.

Éteinte tant que COLLECTE_DOSSIER est vide : ne jamais la définir en production.
Les photos sont rangées comme sur le Drive : <dossier>/<personne>/<geste>/<photo>.jpg
"""
import re
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Path, Request, UploadFile
from fastapi.responses import FileResponse

from .reconnaissance import ImageRefusee, ServeurOccupe

NOM_PHOTO = re.compile(r"[a-z_]+_\d{8}_\d{6}_\d{6}\.jpg")
Personne = Annotated[str, Path(pattern=r"^[A-Za-zÀ-ÿ-]{1,40}$")]


def activee(requete: Request):
    if requete.app.state.config.dossier_collecte is None:
        raise HTTPException(404, "collecte désactivée (COLLECTE_DOSSIER)")


def depuis_le_site(x_collecte: str | None = Header(default=None)):
    """Cet en-tête oblige le navigateur à vérifier CORS : un autre site ne peut pas écrire ici."""
    if x_collecte != "1":
        raise HTTPException(403, "en-tête X-Collecte manquant")


def dossier_geste(requete: Request, personne: Personne, geste: str):
    if geste not in requete.app.state.reconnaisseur.classes:
        raise HTTPException(404, "geste inconnu")
    return requete.app.state.config.dossier_collecte / personne / geste


def photo_existante(nom: str, dossier=Depends(dossier_geste)):
    if not NOM_PHOTO.fullmatch(nom) or not (dossier / nom).is_file():
        raise HTTPException(404, "photo introuvable")
    return dossier / nom


routes = APIRouter(prefix="/api/collecte", dependencies=[Depends(activee)])


@routes.get("/{personne}")
def lister(requete: Request, personne: Personne):
    """Photos déjà prises, de la plus récente à la plus ancienne, par geste."""
    racine = requete.app.state.config.dossier_collecte
    return {
        "dossier": str(racine / personne),
        "photos": {g: sorted((f.name for f in (racine / personne / g).glob("*.jpg")), reverse=True)
                   for g in requete.app.state.reconnaisseur.classes},
    }


@routes.post("/{personne}/{geste}", status_code=201, dependencies=[Depends(depuis_le_site)])
def enregistrer(requete: Request, geste: str, image: UploadFile, dossier=Depends(dossier_geste)):
    octets = image.file.read(requete.app.state.config.taille_max_octets + 1)
    if len(octets) > requete.app.state.config.taille_max_octets:
        raise HTTPException(413, "image trop lourde")
    if not octets.startswith(b"\xff\xd8"):
        raise HTTPException(422, "JPEG attendu")
    try:
        mains = len(requete.app.state.reconnaisseur.predire(octets)["mains"])
    except ImageRefusee as e:
        raise HTTPException(422, str(e))
    except ServeurOccupe as e:
        raise HTTPException(503, str(e))
    dossier.mkdir(parents=True, exist_ok=True)
    nom = f"{geste}_{datetime.now():%Y%m%d_%H%M%S_%f}.jpg"
    with open(dossier / nom, "xb") as f:
        f.write(octets)
    return {"nom": nom, "mains": mains}


@routes.get("/{personne}/{geste}/{nom}")
def voir(photo=Depends(photo_existante)):
    return FileResponse(photo, media_type="image/jpeg")


@routes.delete("/{personne}/{geste}/{nom}", status_code=204, dependencies=[Depends(depuis_le_site)])
def retirer(requete: Request, photo=Depends(photo_existante)):
    """Déplace la photo dans .corbeille : une erreur de clic reste réparable."""
    corbeille = requete.app.state.config.dossier_collecte / ".corbeille"
    corbeille.mkdir(exist_ok=True)
    photo.rename(corbeille / photo.name)
