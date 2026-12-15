#!/usr/bin/env bash
# Exécuté SUR le serveur par deploy.ps1 : installe le code reçu et (re)lance la stack.
set -euo pipefail

APP_DIR="$HOME/comptascan"
cd "$APP_DIR"

DOMAIN="$(grep -E '^DOMAIN=' .env | cut -d= -f2-)"
if [ -z "$DOMAIN" ]; then
  echo "DOMAIN absent de .env" >&2
  exit 1
fi

echo "== Clés JWT de production (générées une seule fois, jamais copiées depuis le PC)"
mkdir -p infra/keys
if ! sudo test -f infra/keys/private.pem; then
  openssl genrsa -out infra/keys/private.pem 2048
  openssl rsa -in infra/keys/private.pem -pubout -out infra/keys/public.pem
fi
# Lisibles uniquement par l'utilisateur non-root des conteneurs (uid 10001)
sudo chown 10001 infra/keys/*.pem
sudo chmod 600 infra/keys/private.pem
sudo chmod 644 infra/keys/public.pem
chmod 600 .env

# Juste après setup-server.sh, le groupe docker n'est pas encore actif dans cette session
DOCKER="docker"
docker info >/dev/null 2>&1 || DOCKER="sudo docker"

echo "== Configuration Traefik pour $DOMAIN"
sed "s/__DOMAIN__/$DOMAIN/g" infra/traefik/traefik.prod.yml.template > infra/traefik/traefik.prod.yml

echo "== Construction et démarrage"
cd infra
$DOCKER compose --env-file ../.env -f docker-compose.yml -f docker-compose.prod.yml up -d --build --remove-orphans
$DOCKER image prune -f >/dev/null
$DOCKER compose --env-file ../.env -f docker-compose.yml -f docker-compose.prod.yml ps
echo "== Sauvegarde quotidienne (02:30) et surveillance (toutes les 5 min)"
cd "$APP_DIR"   # on est encore dans infra/ après docker compose
chmod +x infra/deploy/*.sh
CRON_BACKUP="30 2 * * * $APP_DIR/infra/deploy/backup.sh >> $HOME/comptascan-backup.log 2>&1"
CRON_HEALTH="*/5 * * * * $APP_DIR/infra/deploy/healthcheck.sh >> $HOME/comptascan-health.log 2>&1"
# crontab vide : grep -v ne renvoie rien (code 1), ce qui ferait échouer le pipeline sous pipefail
( { crontab -l 2>/dev/null || true; } | { grep -v -e 'infra/deploy/backup.sh' -e 'infra/deploy/healthcheck.sh' || true; }
  echo "$CRON_BACKUP"; echo "$CRON_HEALTH" ) | crontab -

echo "Déployé : https://$DOMAIN"
