#!/usr/bin/env bash
# Restauration d'une sauvegarde de backup.sh. ÉCRASE les données actuelles.
#   ./restore.sh ~/comptascan-backups/db_2026-12-15_0230.sql.gz ~/comptascan-backups/factures_2026-12-15_0230.tar.gz
set -euo pipefail

DB_ARCHIVE="${1:?Usage : restore.sh <db_….sql.gz> [factures_….tar.gz]}"
FILES_ARCHIVE="${2:-}"
APP_DIR="$HOME/comptascan"

DOCKER="docker"
docker info >/dev/null 2>&1 || DOCKER="sudo docker"
compose() { (cd "$APP_DIR/infra" && $DOCKER compose --env-file ../.env -f docker-compose.yml -f docker-compose.prod.yml "$@"); }
PG_USER="$(grep -E '^POSTGRES_USER=' "$APP_DIR/.env" | cut -d= -f2- || true)"
PG_USER="${PG_USER:-comptascan}"

read -r -p "Les données actuelles seront remplacées par $DB_ARCHIVE. Taper RESTAURER pour continuer : " ok
[ "$ok" = "RESTAURER" ] || { echo "Annulé."; exit 1; }

APPS="auth-service cabinet-service invoice-service notification-service ocr-service extraction-service"
compose stop $APPS
gunzip -c "$DB_ARCHIVE" | compose exec -T postgres psql -U "$PG_USER" -d postgres -v ON_ERROR_STOP=0 >/dev/null
if [ -n "$FILES_ARCHIVE" ]; then
  compose run --rm --no-deps -T --entrypoint sh invoice-service \
    -c 'rm -rf /data/factures/* && tar xzf - -C /data' < "$FILES_ARCHIVE"
fi
compose start $APPS
echo "Restauration terminée."
