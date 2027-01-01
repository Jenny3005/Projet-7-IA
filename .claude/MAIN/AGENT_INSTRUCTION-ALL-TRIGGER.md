# Instructions agent : déployer HandVision (tous périmètres)

| Service | Adresse publique | Sur le serveur |
|---|---|---|
| Site | https://handvision-ia-projet.totonlionel.com | `/var/www/handvision-ia-projet/handvision-ia-projet.totonlionel.com` (nginx) |
| API | https://backend-handvision-ia-projet.totonlionel.com/api/… | conteneur `backend-handvision-ia-projet-api`, `127.0.0.1:8710` |

## 0. Deux façons de déployer

**Par GitHub Actions (active).** Chaque push sur `lionel` lance les tests, puis **déploie en production**,
y compris le push d'un autre membre du groupe. Il faut les secrets du dépôt (`./push_secret_to_github.sh`)
et la variable `DEPLOIEMENT_ACTIF` à `oui`. Pour éteindre : `gh variable set DEPLOIEMENT_ACTIF --body non`.
Le dépôt a plusieurs collaborateurs : toute personne ayant l'accès en écriture peut utiliser ces secrets,
donc la clé SSH du serveur, dans un workflow.

**Depuis le PC.** Avec les identifiants de `.env.prod` :

```bash
./SCRIPTS/deployer.sh            # backend puis frontend
./SCRIPTS/deployer.sh backend    # ou frontend
```

Le script déploie les fichiers **présents sur le PC**, même non commités : lire `git status --short` avant.

| Changement | Workflow |
|---|---|
| `BACKEND/**`, `shared/**`, `hand_landmarker.task`, `.dockerignore`, scripts et vhost du backend | `backend-ci.yml` |
| `FRONTEND/**`, scripts et vhost du frontend | `frontend-ci.yml` |

`ENGINE/` ne déclenche rien, sauf `ENGINE/P3_preparation_base/hand_landmarker.task`, embarqué dans l'image.

## 1. Prérequis

- `.env.prod` à la racine (modèle : `.env.prod.example`), en `chmod 600`, ignoré par Git. Variables :
  `IP_SERVEUR`, `USER_SERVEUR`, `CERTBOT_EMAIL`, `DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN`, et
  `SSH_SERVEUR` en **dernière** position (clé multiligne).
- DNS des deux domaines vers le serveur, sinon le certificat échoue.
- Docker et pnpm sur le PC.

## 2. Certificats

`configure_ssl.sh` utilise certbot en mode **webroot** (`/var/www/certbot-handvision-ia-projet`) :
nginx n'est pas arrêté, les autres sites restent en ligne. Ne pas revenir au mode `standalone`.
Le bloc `/.well-known/acme-challenge/` des vhosts sert aux renouvellements : ne pas l'enlever.

## 3. Protocole avant un push

1. `git status --short` et `git diff --stat` : repérer les fichiers non voulus.
2. Tests et build du périmètre (§1 des docs BACKEND et FRONTEND).
3. `git add <fichier>` un par un, puis
   `git diff --cached | grep -iE 'token|password|BEGIN .*PRIVATE'` : seulement des noms de variables.
4. Aucune image : `git diff --cached --name-only | grep -iE '\.(jpe?g|png|heic|zip|keras)$'` doit être vide.
5. `git push origin lionel` **seulement sur demande explicite**, puis `gh run list --branch lionel --limit 4`.

## 4. Serveur partagé

Il héberge beaucoup d'autres projets (2 cœurs, 8 Go). Le conteneur est limité à 1 cœur et 1 Go.
L'alias `lionel_admin_serveur` voit les conteneurs, mais son `sudo` demande un mot de passe.
SSH sert à vérifier, jamais à corriger à la main sans accord.

Les scripts imposent `IdentitiesOnly=yes` : sans cela, l'agent SSH propose trop de clés et le serveur
refuse (« Too many authentication failures »).

## 5. Vérification finale

```bash
curl -s -w '\n%{http_code}\n' https://backend-handvision-ia-projet.totonlionel.com/api/health
curl -s -o /dev/null -w '%{http_code}\n' https://handvision-ia-projet.totonlionel.com/
ssh lionel_admin_serveur "docker ps --filter name=backend-handvision-ia-projet --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'"
```

Attendu : `{"ok":true,"modele":"…","collecte":false}`, `200`, `200`, conteneur `(healthy)`.
`collecte` doit toujours être `false` en production. Finir par un essai réel de la caméra dans le navigateur.
