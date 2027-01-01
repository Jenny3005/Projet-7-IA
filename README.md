# HandVision AI : reconnaissance des gestes de la main par CNN

Projet 7, groupe 17, Master IFRI. Le système reconnaît 10 gestes de la main en temps réel
avec un réseau de neurones convolutif (CNN), à partir d'une webcam.

Gestes : poing, main_ouverte, pouce, v, un_doigt, coeur, appel, corne, deux_pouces, ok,
plus la classe aucun_geste.

## Fonctionnement de la démo web

```
Navigateur (webcam) ──image──► BACKEND : MediaPipe trouve la main → recadrage → CNN
        ▲                                         │
        └────────── geste et probabilités ◄───────┘
```

## Organisation du dépôt

| Dossier | Contenu |
|---|---|
| `ENGINE/` | tout le travail sur le modèle : données, entraînement (dont Kaggle), évaluation, application de bureau |
| `BACKEND/` | API FastAPI de la démo ; `modele/` contient le CNN en service |
| `FRONTEND/` | site de la démo (React) |
| `shared/` | recadrage et liste des gestes, communs à `ENGINE/` et `BACKEND/` |
| `NGINX/`, `SCRIPTS/` | configuration nginx et scripts de déploiement |

## Lancer la démo en local

```bash
cd BACKEND && python3.12 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/uvicorn app.main:app --port 8710      # API  → http://localhost:8710/docs
cd FRONTEND && pnpm install && pnpm dev         # site → http://localhost:3018 (autre terminal)
```

Tests : `cd BACKEND && .venv/bin/pytest`.

## Mettre en ligne

| | Adresse prévue |
|---|---|
| Site | https://handvision-ia-projet.totonlionel.com |
| API | https://backend-handvision-ia-projet.totonlionel.com/api/health |

```bash
cp .env.prod.example .env.prod && chmod 600 .env.prod    # puis remplir
./SCRIPTS/deployer.sh                                    # ou : backend, frontend
```

GitHub Actions teste chaque push sur `lionel`, mais ne déploie que si la variable de dépôt
`DEPLOIEMENT_ACTIF` vaut `oui` et si les secrets ont été envoyés (`./push_secret_to_github.sh`).
Attention : tout collaborateur du dépôt peut alors utiliser la clé SSH du serveur dans un workflow.

Au tout premier déploiement, nginx s'arrête quelques secondes pour créer chaque certificat :
tous les sites du serveur sont coupés pendant ce temps.

## Données et modèles

Les images ne sont pas sur GitHub : [Drive du projet](https://drive.google.com/drive/folders/17HmZYGN5g2BV3bb-5zYFOv-6EGC93sul?usp=drive_link).

## Équipe
[Noms des membres et rôles]
