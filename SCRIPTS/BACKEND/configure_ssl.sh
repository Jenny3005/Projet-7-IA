#!/bin/bash
# Obtient le certificat Let's Encrypt de backend-handvision-ia-projet.totonlionel.com s'il n'existe pas.
# nginx n'est jamais arrêté (serveur partagé) : un vhost HTTP provisoire, remplacé ensuite par
# celui de NGINX/, répond au contrôle de Let's Encrypt. Les renouvellements passent par le même dossier.
set -euo pipefail

KEY="${1:?Usage: configure_ssl.sh <key.pem>}"
: "${USER_SERVEUR:?}"
: "${IP_SERVEUR:?}"
: "${CERTBOT_EMAIL:?}"

DOMAIN="backend-handvision-ia-projet.totonlionel.com"
WEBROOT="/var/www/certbot-handvision-ia-projet"
SSH_OPTS=(-i "$KEY" -o IdentitiesOnly=yes -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR)
REMOTE="${USER_SERVEUR}@${IP_SERVEUR}"

echo "Vérification du certificat SSL pour $DOMAIN sur le serveur..."
ssh "${SSH_OPTS[@]}" "$REMOTE" bash <<EOF
set -euo pipefail
if sudo test -f /etc/letsencrypt/live/$DOMAIN/fullchain.pem; then
  echo "Certificat SSL présent pour $DOMAIN. Pas de création nécessaire."
else
  echo "Pas de certificat SSL pour $DOMAIN. Lancement de certbot..."
  sudo mkdir -p $WEBROOT
  sudo tee /etc/nginx/sites-available/$DOMAIN.conf >/dev/null <<'VHOST'
server {
    listen 80;
    server_name $DOMAIN;
    location ^~ /.well-known/acme-challenge/ { root $WEBROOT; }
    location / { return 404; }
}
VHOST
  sudo ln -sf /etc/nginx/sites-available/$DOMAIN.conf /etc/nginx/sites-enabled/$DOMAIN.conf
  if ! sudo nginx -t; then
    sudo rm -f /etc/nginx/sites-enabled/$DOMAIN.conf
    exit 1
  fi
  sudo systemctl reload nginx
  sudo certbot certonly --webroot -w $WEBROOT -d $DOMAIN --non-interactive --agree-tos -m '$CERTBOT_EMAIL' \
    --deploy-hook 'systemctl reload nginx'
fi
EOF

echo "Script SSL terminé pour $DOMAIN."
