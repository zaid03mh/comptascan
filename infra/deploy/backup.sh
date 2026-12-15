#!/usr/bin/env bash
# Sauvegarde quotidienne (cron, installée par deploy.sh) : bases PostgreSQL + images de factures.
# Les archives restent sur le serveur KEEP_DAYS jours ; fetch-backups.ps1 en rapatrie une copie
# hors du serveur (sur le PC), indispensable si la VM est perdue.
set -euo pipefail

APP_DIR="$HOME/comptascan"
BACKUP_DIR="${BACKUP_DIR:-$HOME/comptascan-backups}"
KEEP_DAYS="${KEEP_DAYS:-14}"
STAMP="$(date +%Y-%m-%d_%H%M)"

DOCKER="docker"
docker info >/dev/null 2>&1 || DOCKER="sudo docker"
compose() { (cd "$APP_DIR/infra" && $DOCKER compose --env-file ../.env -f docker-compose.yml -f docker-compose.prod.yml "$@"); }

mkdir -p "$BACKUP_DIR"
chmod 700 "$BACKUP_DIR"
PG_USER="$(grep -E '^POSTGRES_USER=' "$APP_DIR/.env" | cut -d= -f2- || true)"
PG_USER="${PG_USER:-comptascan}"

db="$BACKUP_DIR/db_$STAMP.sql.gz"
files="$BACKUP_DIR/factures_$STAMP.tar.gz"

# Écrit d'abord dans un fichier temporaire : une sauvegarde ratée ne remplace jamais une bonne
compose exec -T postgres pg_dumpall -U "$PG_USER" --clean --if-exists | gzip > "$db.tmp"
gzip -t "$db.tmp" && mv "$db.tmp" "$db"

compose exec -T invoice-service tar czf - -C /data factures > "$files.tmp"
tar tzf "$files.tmp" >/dev/null && mv "$files.tmp" "$files"

chmod 600 "$db" "$files"
find "$BACKUP_DIR" -maxdepth 1 -name '*.gz' -mtime +"$KEEP_DAYS" -delete

echo "$(date -Is) sauvegarde OK : $(du -h "$db" | cut -f1) base, $(du -h "$files" | cut -f1) factures"
