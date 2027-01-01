# Instructions agent : BACKEND

API FastAPI sans TensorFlow. Lire avant : [`../MAIN/AGENT_INSTRUCTION-ALL-TRIGGER.md`](../MAIN/AGENT_INSTRUCTION-ALL-TRIGGER.md).

Image → MediaPipe (`shared/handvision_commun/squelette.py`) → dessin du squelette et de son miroir →
CNN ONNX → moyenne. Aucune image n'est enregistrée par `/api/predire`.

## 1. Vérifications locales

```bash
cd BACKEND
.venv/bin/python -m pytest -q
.venv/bin/uvicorn app.main:app --port 8710
```

## 2. Modèle

`modele/handvision.onnx` et `modele/modele.json` vont ensemble et sont écrits par
`ENGINE/export_onnx/exporter.py`. Ne pas les modifier à la main. Le champ `recadrage` (`centre`, `main`,
`squelette`) doit être celui de l'entraînement.

`shared/` sert aussi à l'entraînement : changer le dessin ou la détection oblige à **réentraîner**.

## 3. Ce que fait le déploiement

1. `build_push_docker_img.sh` : image construite depuis la racine (liste blanche dans `.dockerignore`),
   poussée sur Docker Hub. Le premier envoi est long, les suivants ne renvoient que ce qui a changé.
2. `configure_ssl.sh` : certificat, s'il n'existe pas.
3. `pull_docker_img_executor.sh` : copie du compose, `pull`, `up -d`, attente de l'état `healthy`.
4. `setup_nginx_config.sh`, puis `reload_nginx.sh`.

## 4. Pièges

- `COLLECTE_DOSSIER` active la page de collecte, sans mot de passe : **jamais en production**.
- CORS : seule l'adresse du site est autorisée (`CORS_ORIGINS`). Ne pas ajouter d'en-têtes CORS dans nginx.
- nginx limite `/api/predire` à 12 images par seconde et par adresse IP (erreur 429 au-delà).
- Journaux : `ssh lionel_admin_serveur "docker logs --tail 50 backend-handvision-ia-projet-api"`.
