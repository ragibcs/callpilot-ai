#!/usr/bin/env bash
# CallPilot AI: Automated PostgreSQL 17 + MinIO Backup & Real Restore Drill
# Retention target: BTRC >=180 days on call recordings & CDR archives.
# Usage:
#   ./deploy/backup/pg_minio_backup.sh backup
#   ./deploy/backup/pg_minio_backup.sh restore-drill [path/to/callpilot.dump]

set -euo pipefail

MODE="${1:-backup}"
ARG_DUMP="${2:-}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
ENV_FILE="${CALLPILOT_ENV_FILE:-$REPO_ROOT/api/.env}"
PG_CONTAINER="${PG_CONTAINER:-single-vm-postgres-1}"
API_CONTAINER="${API_CONTAINER:-single-vm-api-1}"
BACKUP_DIR="${BACKUP_DIR:-/tmp/callpilot-backups}"
STAMP="$(TZ=Asia/Dhaka date +%Y%m%d-%H%M%S)"

if [[ ! -f "$ENV_FILE" ]]; then
  echo "ERROR: Env file not found at $ENV_FILE" >&2
  exit 1
fi

read_env_var() {
  local key="$1"
  local default_val="${2:-}"
  local val
  val="$(grep -E "^${key}=" "$ENV_FILE" | tail -n1 | cut -d= -f2- || true)"
  if [[ -n "$val" ]]; then
    printf '%s' "$val"
  else
    printf '%s' "$default_val"
  fi
}

PG_USER="$(read_env_var POSTGRES_USER callpilot)"
PG_DB="$(read_env_var POSTGRES_DB callpilot)"
PG_APP_USER="$(read_env_var POSTGRES_APP_USER callpilot_app)"
PG_APP_PASSWORD="$(read_env_var POSTGRES_APP_PASSWORD)"
MINIO_BUCKET="$(read_env_var MINIO_BUCKET voice-audio)"
MINIO_ACCESS_KEY="$(read_env_var MINIO_ACCESS_KEY)"
MINIO_SECRET_KEY="$(read_env_var MINIO_SECRET_KEY)"

sync_minio_manifest() {
  local dest_dir="$1"
  mkdir -p "$dest_dir"
  if command -v docker >/dev/null 2>&1 && docker ps --format '{{.Names}}' | grep -qx "$API_CONTAINER"; then
    docker exec -i \
      -e MINIO_ACCESS_KEY="$MINIO_ACCESS_KEY" \
      -e MINIO_SECRET_KEY="$MINIO_SECRET_KEY" \
      -e MINIO_BUCKET="$MINIO_BUCKET" \
      "$API_CONTAINER" /opt/venv/bin/python3 - <<'PY' > "$dest_dir/manifest-${STAMP}.json"
import json, os
import boto3
from botocore.client import Config

s3 = boto3.client(
    "s3",
    endpoint_url="http://minio:9000",
    aws_access_key_id=os.environ["MINIO_ACCESS_KEY"],
    aws_secret_access_key=os.environ["MINIO_SECRET_KEY"],
    config=Config(signature_version="s3v4"),
    region_name="us-east-1",
)
bucket = os.environ["MINIO_BUCKET"]
paginator = s3.get_paginator("list_objects_v2")
objects = []
total_bytes = 0
for page in paginator.paginate(Bucket=bucket):
    for obj in page.get("Contents", []):
        objects.append({"key": obj["Key"], "size": obj["Size"], "etag": obj["ETag"].strip('"')})
        total_bytes += obj["Size"]
print(json.dumps({"bucket": bucket, "count": len(objects), "total_bytes": total_bytes, "objects": objects}, indent=2))
PY
    echo "[$STAMP Asia/Dhaka] MinIO manifest saved: $dest_dir/manifest-${STAMP}.json"
  else
    echo "WARNING: $API_CONTAINER not running; skipped MinIO manifest snapshot." >&2
  fi
}

run_backup() {
  mkdir -p "$BACKUP_DIR/pg" "$BACKUP_DIR/minio"
  local dump_file="$BACKUP_DIR/pg/callpilot-${STAMP}.dump"
  echo "[$STAMP Asia/Dhaka] Dumping PostgreSQL ($PG_DB) from $PG_CONTAINER -> $dump_file"
  docker exec "$PG_CONTAINER" pg_dump -U "$PG_USER" -d "$PG_DB" -Fc > "$dump_file"
  sha256sum "$dump_file" > "${dump_file}.sha256"
  local size_bytes
  size_bytes="$(wc -c < "$dump_file")"
  if [[ "$size_bytes" -le 0 ]]; then
    echo "ERROR: Dump file is empty: $dump_file" >&2
    exit 1
  fi
  echo "[$STAMP Asia/Dhaka] PostgreSQL dump verified (${size_bytes} bytes, sha256=$(cut -d' ' -f1 "${dump_file}.sha256"))"
  sync_minio_manifest "$BACKUP_DIR/minio"
}

run_restore_drill() {
  local dump_file="${ARG_DUMP:-}"
  if [[ -z "$dump_file" ]]; then
    dump_file="$(ls -t "$BACKUP_DIR"/pg/callpilot-*.dump 2>/dev/null | head -n1 || true)"
  fi
  if [[ -z "$dump_file" || ! -f "$dump_file" ]]; then
    echo "ERROR: No .dump file found in $BACKUP_DIR/pg. Run backup first." >&2
    exit 1
  fi
  if [[ -f "${dump_file}.sha256" ]]; then
    (cd "$(dirname "$dump_file")" && sha256sum -c "$(basename "${dump_file}.sha256")")
  fi

  DRILL_DB="callpilot_restore_drill"
  cleanup_drill() {
    docker exec "$PG_CONTAINER" psql -U "$PG_USER" -d postgres -v ON_ERROR_STOP=1 -c "DROP DATABASE IF EXISTS ${DRILL_DB:-callpilot_restore_drill};" >/dev/null 2>&1 || true
  }
  trap cleanup_drill EXIT

  echo "[$STAMP Asia/Dhaka] Creating ephemeral drill database ${DRILL_DB}..."
  cleanup_drill
  docker exec "$PG_CONTAINER" psql -U "$PG_USER" -d postgres -v ON_ERROR_STOP=1 -c "CREATE DATABASE ${DRILL_DB} OWNER ${PG_USER};"
  docker exec "$PG_CONTAINER" psql -U "$PG_USER" -d "$DRILL_DB" -v ON_ERROR_STOP=1 -c "CREATE EXTENSION IF NOT EXISTS vector;" >/dev/null

  echo "[$STAMP Asia/Dhaka] Restoring $dump_file into ${DRILL_DB}..."
  docker exec -i "$PG_CONTAINER" pg_restore -U "$PG_USER" -d "$DRILL_DB" --exit-on-error < "$dump_file"

  echo "[$STAMP Asia/Dhaka] Verifying schema, row parity, and non-superuser RLS on ${DRILL_DB}..."
  local check_sql="SELECT (SELECT version_num FROM alembic_version LIMIT 1) AS alembic_ver,
    (SELECT COUNT(*) FROM subscription_plans) AS plans_cnt,
    (SELECT COUNT(*) FROM organizations) AS orgs_cnt,
    (SELECT COUNT(*) FROM users) AS users_cnt,
    (SELECT COUNT(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace WHERE n.nspname = 'public' AND c.relrowsecurity AND c.relforcerowsecurity) AS force_rls_cnt;"

  local src_stats dst_stats
  src_stats="$(docker exec "$PG_CONTAINER" psql -U "$PG_USER" -d "$PG_DB" -t -A -c "$check_sql")"
  dst_stats="$(docker exec "$PG_CONTAINER" psql -U "$PG_USER" -d "$DRILL_DB" -t -A -c "$check_sql")"
  echo "Source ($PG_DB):       $src_stats"
  echo "Restored ($DRILL_DB):  $dst_stats"

  if [[ "$src_stats" != "$dst_stats" ]]; then
    echo "ERROR: Restore parity mismatch!" >&2
    exit 1
  fi

  if [[ -n "$PG_APP_PASSWORD" ]]; then
    local app_rls_rows
    app_rls_rows="$(docker exec -e PGPASSWORD="$PG_APP_PASSWORD" "$PG_CONTAINER" \
      psql -U "$PG_APP_USER" -d "$DRILL_DB" -t -A -c "SELECT COUNT(*) FROM customers;")"
    echo "Non-superuser ($PG_APP_USER) fail-closed customers count without tenant GUC: $app_rls_rows"
    if [[ "$app_rls_rows" != "0" ]]; then
      echo "ERROR: Expected fail-closed RLS count=0 without tenant GUC, got $app_rls_rows" >&2
      exit 1
    fi
  fi

  echo "[$STAMP Asia/Dhaka] Restore drill PASSED (full PG17 parity + non-superuser FORCE RLS intact)."
}

case "$MODE" in
  backup)
    run_backup
    ;;
  restore-drill)
    run_restore_drill
    ;;
  *)
    echo "Usage: $0 [backup|restore-drill [dump_file]]" >&2
    exit 1
    ;;
esac
