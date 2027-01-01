# BACKEND : API de la démo

FastAPI. Reçoit une image, trouve les mains (MediaPipe), recadre comme à l'entraînement, puis interroge le CNN.
Les images restent en mémoire le temps du calcul : aucune n'est enregistrée.

| Méthode | Route | Rôle |
|---|---|---|
| GET | `/api/health` | état de l'API |
| GET | `/api/modele` | modèle en service, précision mesurée et conditions du test |
| GET | `/api/gestes` | contenu de `shared/gestes.json` |
| POST | `/api/predire` | champ de formulaire `image` (JPEG, PNG ou WebP, 5 Mo au plus) → geste, probabilités, points des mains |
| GET, POST, DELETE | `/api/collecte/…` | prise de photos pour la base, seulement si `COLLECTE_DOSSIER` est défini (jamais en production) |

`modele/` contient le CNN au format ONNX (`handvision.onnx`) et sa fiche (`modele.json`).
La fiche indique le recadrage utilisé à l'entraînement ; l'API applique le même.
Pour changer de modèle : `ENGINE/export_onnx/exporter.py`.
