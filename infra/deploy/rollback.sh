#!/usr/bin/env bash
# Revient à la version précédente du code (conservée par deploy.ps1 dans ~/comptascan-releases).
#   bash ~/comptascan/infra/deploy/rollback.sh            # dernière version gardée
#   bash ~/comptascan/infra/deploy/rollback.sh <archive>  # une version précise
#
# Les données ne bougent pas. Les migrations de ComptaScan n'ajoutent que des colonnes ou
# des tables : l'ancienne version fonctionne avec la base mise à jour. Pour revenir aussi
# sur les données, restaurer la sauvegarde faite juste avant le déploiement (restore.sh).
set -euo pipefail

APP_DIR="$HOME/comptascan"
RELEASES="$HOME/comptascan-releases"
ARCHIVE="${1:-$(ls -1t "$RELEASES"/*.tar.gz 2>/dev/null | head -n 1 || true)}"

if [ -z "$ARCHIVE" ] || [ ! -f "$ARCHIVE" ]; then
  echo "Aucune version précédente dans $RELEASES" >&2
  exit 1
fi
echo "== Retour à $(basename "$ARCHIVE")"

cd "$APP_DIR"
find . -mindepth 1 -maxdepth 1 ! -name .env ! -name infra -exec rm -rf {} +
find infra -mindepth 1 -maxdepth 1 ! -name keys -exec rm -rf {} + 2>/dev/null || true
tar -xzf "$ARCHIVE"
sed -i 's/\r$//' infra/deploy/*.sh
bash infra/deploy/deploy.sh
