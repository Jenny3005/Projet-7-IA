# FRONTEND : site de la démo

Vite, React 19, TanStack Router et Query, shadcn/ui. Point de départ : le gabarit shadcn-admin (licence MIT, voir `LICENSE`).

| Page | Contenu |
|---|---|
| En direct | webcam, points de la main, geste reconnu et probabilités |
| Tester une photo | analyse d'une seule image |
| Collecte | prise de photos pour la base d'entraînement ; visible seulement en local, si `COLLECTE_DOSSIER` est défini dans `BACKEND/.env` |
| Gestes | les 10 gestes appris |
| Modèle | modèle en service et précision mesurée |
| Paramètres | URL du BACKEND et confiance minimale (gardés dans le navigateur) |

```bash
pnpm install
pnpm dev          # http://localhost:3018 (le BACKEND doit tourner sur 8710)
pnpm build
```

La webcam exige une adresse en `https://` (ou `localhost`).
