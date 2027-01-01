# Instructions agent : FRONTEND

Vite, React 19, TanStack, shadcn/ui, pnpm. Lire avant :
[`../MAIN/AGENT_INSTRUCTION-ALL-TRIGGER.md`](../MAIN/AGENT_INSTRUCTION-ALL-TRIGGER.md).

## 1. Vérifications locales

```bash
cd FRONTEND
pnpm install --frozen-lockfile
pnpm lint && pnpm build
pnpm dev            # http://localhost:3018, avec l'API locale sur 8710
```

## 2. Ce que fait le déploiement

`build.sh` (build puis `rsync --delete` de `dist/`), `configure_ssl.sh`, `deploy_config.sh`, `reload_nginx.sh`.

`VITE_API_URL` est **figée au moment du build** (adresse de l'API, sans `/api`).

## 3. Pièges

- La caméra exige `https://` (ou `localhost`).
- Les réglages (adresse de l'API, confiance minimale) sont gardés dans le navigateur : un navigateur qui
  a déjà enregistré d'autres valeurs les garde, même après un déploiement.
- La page Collecte ne s'affiche que si l'API annonce `collecte: true`, donc jamais en production.
- Le miroir de la caméra est seulement visuel : l'image envoyée n'est pas retournée.
