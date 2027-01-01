#!/bin/bash
# Envoie les archives publiques du jeu de données (ENGINE/dataset_public/preparer.py) sur le serveur.
#   ../dataset_public/*.zip -> /var/www/handvision-ia-projet/donnees (hors du build, jamais effacé par build.sh)
# Usage: envoyer_dataset.sh <key.pem> [DOSSIER]
set -euo pipefail

KEY="${1:?Usage: envoyer_dataset.sh <key.pem> [DOSSIER]}"
: "${USER_SERVEUR:?}"
: "${IP_SERVEUR:?}"
SOURCE="${2:-$(cd "$(dirname "$0")/../../.." && pwd)/dataset_public}"
CIBLE="/var/www/handvision-ia-projet/donnees"
SSH_OPTS=(-i "$KEY" -o IdentitiesOnly=yes -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR)
REMOTE="${USER_SERVEUR}@${IP_SERVEUR}"

for f in handvision-photos.zip handvision-squelettes.zip; do
  [ -f "$SOURCE/$f" ] || { echo "ERREUR : $SOURCE/$f introuvable" >&2; exit 1; }
done
ssh "${SSH_OPTS[@]}" "$REMOTE" "df -h /var/www | tail -1; sudo mkdir -p '$CIBLE' && sudo chown ${USER_SERVEUR}:${USER_SERVEUR} '$CIBLE'"
rsync -a --partial --chmod=F644 -e "ssh ${SSH_OPTS[*]}" "$SOURCE"/handvision-{photos,squelettes}.zip "$REMOTE:$CIBLE/"
echo "Jeu de données envoyé."
