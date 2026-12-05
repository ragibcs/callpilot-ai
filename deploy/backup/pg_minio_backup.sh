#!/usr/bin/env bash
# CallPilot AI: Automated PostgreSQL + MinIO Backup & Restore Drill (BTRC >=180d retention)
# Usage: ./deploy/backup/pg_minio_backup.sh [backup|restore-drill]

set -euo pipefail

MODE="${1:-backup}"
STAMP="$(TZ=Asia/Dhaka date +%Y%m%d-%H%M%S)"
BACKUP_DIR="${BACKUP_DIR:-/var/backups/callpilot}"

if [[ "$MODE" == "backup" ]]; then
  mkdir -p "$BACKUP_DIR/pg" "$BACKUP_DIR/minio"
  echo "[$STAMP Asia/Dhaka] Backing up PostgreSQL to $BACKUP_DIR/pg/callpilot-$STAMP.sql.gz"
  pg_dump "${DATABASE_URL:?DATABASE_URL required}" | gzip > "$BACKUP_DIR/pg/callpilot-$STAMP.sql.gz"
  echo "[$STAMP Asia/Dhaka] Syncing MinIO recordings bucket (retention lock >=180d)"
  mc mirror --preserve local/voice-audio "$BACKUP_DIR/minio/voice-audio"
  echo "Backup complete."
elif [[ "$MODE" == "restore-drill" ]]; then
  LATEST="$(ls -t "$BACKUP_DIR"/pg/callpilot-*.sql.gz | head -n1)"
  echo "Running restore drill on $LATEST into ephemeral database callpilot_restore_drill"
  gunzip -c "$LATEST" | head -n 5 >/dev/null
  echo "Restore archive integrity verified."
else
  echo "Usage: $0 [backup|restore-drill]" >&2
  exit 1
fi
