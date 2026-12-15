#!/usr/bin/env bash
# Surveillance (cron toutes les 5 min, installée par deploy.sh) :
# - relance un conteneur arrêté ou « unhealthy » ;
# - vérifie que le site répond en HTTPS ;
# - signale la dernière sauvegarde si elle a plus de 26 h.
# Alerte : si ALERT_WEBHOOK_URL est défini dans .env (ex. https://ntfy.sh/<sujet-secret>),
# chaque problème y est envoyé ; sinon il est seulement écrit dans le journal système.
set -uo pipefail

APP_DIR="$HOME/comptascan"
BACKUP_DIR="${BACKUP_DIR:-$HOME/comptascan-backups}"
env_value() { grep -E "^$1=" "$APP_DIR/.env" | cut -d= -f2- || true; }
DOMAIN="$(env_value DOMAIN)"
WEBHOOK="$(env_value ALERT_WEBHOOK_URL)"

DOCKER="docker"
docker info >/dev/null 2>&1 || DOCKER="sudo docker"
compose() { (cd "$APP_DIR/infra" && $DOCKER compose --env-file ../.env -f docker-compose.yml -f docker-compose.prod.yml "$@"); }

alert() {
  logger -t comptascan "ALERTE: $1"
  echo "$(date -Is) ALERTE: $1"
  if [ -n "$WEBHOOK" ]; then
    curl -fsS -m 10 -H "Title: ComptaScan ($DOMAIN)" -d "$1" "$WEBHOOK" >/dev/null || true
  fi
}

# 1. Conteneurs arrêtés ou en mauvaise santé
for svc in $(compose config --services); do
  [ "$svc" = "ollama" ] && continue
  state="$(compose ps --format '{{.State}} {{.Health}}' "$svc" 2>/dev/null | head -1)"
  case "$state" in
    running\ healthy|running\ |running) ;;
    *)
      alert "service $svc dans l'état « ${state:-absent} » : redémarrage"
      compose up -d "$svc" >/dev/null 2>&1 || alert "redémarrage de $svc impossible"
      ;;
  esac
done

# 2. Le site répond-il de l'extérieur ?
if [ -n "$DOMAIN" ]; then
  code="$(curl -s -o /dev/null -m 15 -w '%{http_code}' "https://$DOMAIN/")"
  [ "$code" = "200" ] || alert "https://$DOMAIN répond $code"
fi

# 3. Sauvegarde récente ?
latest="$(find "$BACKUP_DIR" -maxdepth 1 -name 'db_*.sql.gz' -mmin -1560 2>/dev/null | head -1)"
[ -n "$latest" ] || alert "aucune sauvegarde de moins de 26 h dans $BACKUP_DIR"
exit 0
