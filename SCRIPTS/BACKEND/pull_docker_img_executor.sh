#!/bin/bash
# Déploie le BACKEND sur le serveur : copie le compose, récupère l'image et démarre le conteneur.
# Aucun secret applicatif : l'API n'a besoin que de CORS_ORIGINS.
set -euo pipefail

KEY_FILE="${1:?Usage: pull_docker_img_executor.sh <key.pem>}"

CORS_ORIGINS="${CORS_ORIGINS:-https://handvision-ia-projet.totonlionel.com}"
REQUIRED_VARS=(DOCKERHUB_USERNAME DOCKERHUB_TOKEN IP_SERVEUR USER_SERVEUR CORS_ORIGINS)
for v in "${REQUIRED_VARS[@]}"; do
  : "${!v:?Variable $v non définie}"
done

IMAGE_NAME="backend-handvision-ia-projet"
COMPOSE_FILE="$IMAGE_NAME-docker-compose.prod.yml"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

SSH_OPTS=(-i "$KEY_FILE" -o IdentitiesOnly=yes -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR)
REMOTE="$USER_SERVEUR@$IP_SERVEUR"
# Dérivé de USER_SERVEUR : jamais de /home/<compte> en dur.
REMOTE_DIR="/home/$USER_SERVEUR/$IMAGE_NAME"

echo "Préparation de $REMOTE_DIR et copie du compose..."
ssh "${SSH_OPTS[@]}" "$REMOTE" "mkdir -p '$REMOTE_DIR' && chmod 700 '$REMOTE_DIR'"
scp "${SSH_OPTS[@]}" "$SCRIPT_DIR/$COMPOSE_FILE" "$REMOTE:$REMOTE_DIR/"

echo "Démarrage du conteneur..."
{
  echo "set -euo pipefail"
  # Valeurs échappées pour bash (une apostrophe dans un secret ne casse rien).
  for nom in DOCKERHUB_USERNAME DOCKERHUB_TOKEN CORS_ORIGINS REMOTE_DIR COMPOSE_FILE; do
    printf 'export %s=%q\n' "$nom" "${!nom}"
  done
  cat <<'EOF'
CONTENEUR=backend-handvision-ia-projet-api
cd "$REMOTE_DIR"
printf '%s' "$DOCKERHUB_TOKEN" | docker login -u "$DOCKERHUB_USERNAME" --password-stdin
docker compose -f "$COMPOSE_FILE" pull
docker compose -f "$COMPOSE_FILE" up -d --remove-orphans

echo "Attente de l'API (healthcheck)..."
etat=absent
for i in $(seq 1 45); do
  etat="$(docker inspect -f '{{.State.Health.Status}}' "$CONTENEUR" 2>/dev/null || echo absent)"
  [ "$etat" = healthy ] && break
  sleep 2
done
docker ps --filter "name=$CONTENEUR" --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'
if [ "$etat" != healthy ]; then
  echo "ERREUR : l'API n'est pas saine ($etat). Derniers journaux :" >&2
  docker logs --tail 50 "$CONTENEUR" >&2 || true
  exit 1
fi
EOF
} | ssh "${SSH_OPTS[@]}" "$REMOTE" bash -s

echo "Déploiement distant terminé."
