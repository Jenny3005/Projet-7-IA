"""Réglages lus dans les variables d'environnement (fichier .env en local)."""
import os
from dataclasses import dataclass, field
from pathlib import Path

from . import RACINE


def _charger_env(chemin: Path) -> None:
    """Lecteur minimal de .env : CLE=valeur, sans écraser l'environnement existant."""
    if not chemin.exists():
        return
    for ligne in chemin.read_text(encoding="utf-8").splitlines():
        ligne = ligne.strip()
        if ligne and not ligne.startswith("#") and "=" in ligne:
            cle, valeur = ligne.split("=", 1)
            os.environ.setdefault(cle.strip(), valeur.strip())


@dataclass
class Config:
    cors_origins: list[str] = field(default_factory=lambda: [
        x.strip() for x in os.environ.get("CORS_ORIGINS", "http://localhost:3018").split(",") if x.strip()])
    dossier_modele: Path = field(default_factory=lambda: Path(
        os.environ.get("DOSSIER_MODELE", RACINE / "BACKEND" / "modele")))
    detecteur_main: Path = field(default_factory=lambda: Path(
        os.environ.get("DETECTEUR_MAIN", RACINE / "ENGINE" / "P3_preparation_base" / "hand_landmarker.task")))
    # Vide (None) : page de collecte éteinte. À ne définir que sur son propre PC.
    dossier_collecte: Path | None = field(default_factory=lambda: (
        Path(os.environ["COLLECTE_DOSSIER"]) if os.environ.get("COLLECTE_DOSSIER") else None))
    taille_max_octets: int = field(default_factory=lambda: int(
        os.environ.get("TAILLE_MAX_OCTETS", str(5 * 1024 * 1024))))


def charger_config() -> Config:
    _charger_env(RACINE / "BACKEND" / ".env")
    return Config()
