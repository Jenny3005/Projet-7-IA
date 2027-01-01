"""API FastAPI. Lancement : uvicorn app.main:app --reload --port 8710"""
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from .collecte import routes as routes_collecte
from .config import charger_config
from .reconnaissance import ImageRefusee, Reconnaisseur, ServeurOccupe

config = charger_config()


@asynccontextmanager
async def cycle_de_vie(app: FastAPI):
    app.state.reconnaisseur = Reconnaisseur(config)
    yield
    app.state.reconnaisseur.fermer()


app = FastAPI(title="API HandVision – groupe 17", lifespan=cycle_de_vie)
app.state.config = config
app.add_middleware(CORSMiddleware, allow_origins=config.cors_origins,
                   allow_methods=["GET", "POST", "DELETE"], allow_headers=["X-Collecte"])
app.include_router(routes_collecte)


@app.get("/api/health")
def sante(requete: Request):
    return {"ok": True, "modele": requete.app.state.reconnaisseur.fiche["nom"],
            "collecte": config.dossier_collecte is not None}


@app.get("/api/modele")
def modele(requete: Request):
    return requete.app.state.reconnaisseur.fiche


@app.get("/api/gestes")
def gestes(requete: Request):
    return requete.app.state.reconnaisseur.gestes


@app.post("/api/predire")
def predire(requete: Request, image: UploadFile):
    """Reconnaît le geste d'une image. L'image est traitée en mémoire, jamais enregistrée."""
    octets = image.file.read(config.taille_max_octets + 1)
    if len(octets) > config.taille_max_octets:
        raise HTTPException(413, f"image trop lourde ({config.taille_max_octets // 1024 // 1024} Mo au plus)")
    try:
        return requete.app.state.reconnaisseur.predire(octets)
    except ImageRefusee as e:
        raise HTTPException(422, str(e))
    except ServeurOccupe as e:
        raise HTTPException(503, str(e))
