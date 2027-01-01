#!/bin/bash
# Déploie depuis ce PC, avec les mêmes scripts que la CI et les valeurs de .env.prod.
# Les identifiants du serveur restent ainsi sur ce PC, sans passer par GitHub.
#   ./SCRIPTS/deployer.sh            backend puis frontend
#   ./SCRIPTS/deployer.sh backend    (ou frontend)
#   ./SCRIPTS/deployer.sh donnees    archives publiques du jeu de données
set -euo pipefail

RACINE="$(cd "$(dirname "$0")/.." && pwd)"
CIBLE="${1:-tout}"
case "$CIBLE" in tout|backend|frontend|donnees) ;; *) sed -n 2,7p "$0"; exit 1 ;; esac
ENV_FILE="$RACINE/.env.prod"
[ -f "$ENV_FILE" ] || { echo "ERREUR : $ENV_FILE introuvable (modèle : .env.prod.example)" >&2; exit 1; }

# Lecture sans exécuter le fichier ; la clé SSH, multiligne, est en dernière position.
while IFS= read -r ligne || [ -n "$ligne" ]; do
  [[ "$ligne" == SSH_SERVEUR=* ]] && break
  [[ "$ligne" =~ ^[A-Z][A-Z0-9_]*= ]] && export "${ligne%%=*}=${ligne#*=}"
done < "$ENV_FILE"

CLE="$(mktemp)"   # créé en 600
trap 'rm -f "$CLE"' EXIT
awk '/^SSH_SERVEUR=/{sub(/^SSH_SERVEUR=/, ""); print; f=1; next} f{print}' "$ENV_FILE" > "$CLE"
grep -q 'PRIVATE KEY' "$CLE" || { echo "ERREUR : SSH_SERVEUR absente de .env.prod" >&2; exit 1; }

if [ "$CIBLE" = donnees ]; then
  "$RACINE/SCRIPTS/FRONTEND/envoyer_dataset.sh" "$CLE"
  exit
fi
if [ "$CIBLE" != frontend ]; then
  B="$RACINE/SCRIPTS/BACKEND"
  "$B/build_push_docker_img.sh"
  "$B/configure_ssl.sh" "$CLE"
  "$B/pull_docker_img_executor.sh" "$CLE"
  "$B/setup_nginx_config.sh" "$CLE"
  "$B/reload_nginx.sh" "$CLE"
  curl -fsS --retry 5 --retry-delay 3 --retry-all-errors \
    https://backend-handvision-ia-projet.totonlionel.com/api/health; echo
fi
if [ "$CIBLE" != backend ]; then
  F="$RACINE/SCRIPTS/FRONTEND"
  export VITE_API_URL="https://backend-handvision-ia-projet.totonlionel.com"
  "$F/build.sh" "$CLE"
  "$F/configure_ssl.sh" "$CLE"
  "$F/deploy_config.sh" "$CLE"
  "$F/reload_nginx.sh" "$CLE"
  curl -fsS -o /dev/null -w 'démo -> HTTP %{http_code}\n' https://handvision-ia-projet.totonlionel.com/
fi
