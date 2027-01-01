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

## 3. Pages et jeu de données

- `/` page d'accueil, `/documentation`, `/test` caméra en direct, puis `/photo`, `/gestes`, `/modele`, `/parametres`.
- Les styles de la vitrine sont limités à `.vitrine` (`src/components/vitrine/`) : ils ne touchent pas l'application.
- La documentation importe le vrai code (`?raw`) : renommer une fonction affichée fait échouer la page, pas le build.
- `/donnees/*.zip` n'est ni dans Git ni dans le build. Une fois par version :
  `python ENGINE/dataset_public/points.py …`, `preparer.py …` (voir les en-têtes), puis
  `./SCRIPTS/deployer.sh donnees`. Les tailles sont écrites dans les pages : les mettre à jour.

## 4. Pièges

- La caméra exige `https://` (ou `localhost`).
- Les réglages (adresse de l'API, confiance minimale) sont gardés dans le navigateur : un navigateur qui
  a déjà enregistré d'autres valeurs les garde, même après un déploiement.
- La page Collecte ne s'affiche que si l'API annonce `collecte: true`, donc jamais en production.
- Le miroir de la caméra est seulement visuel : l'image envoyée n'est pas retournée.
