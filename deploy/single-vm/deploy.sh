#!/usr/bin/env bash
# CallPilot AI — Single-VM Production Deploy Script
# Usage: PUBLIC_BASE_URL=https://callpilot.example.com.bd ./deploy/single-vm/deploy.sh

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
ENV_FILE="$ROOT_DIR/api/.env"
COMPOSE_FILE="$ROOT_DIR/deploy/single-vm/docker-compose.prod.yml"
HTTP_PORT="${HTTP_PORT:-8080}"
PUBLIC_URL="${PUBLIC_BASE_URL:-http://localhost:${HTTP_PORT}}"

if ! command -v docker >/dev/null 2>&1; then
  echo "ERROR: Docker is required on the VM." >&2
  exit 1
fi

if [[ ! -f "$ENV_FILE" ]]; then
  echo "Generating secure initial $ENV_FILE (0600)..."
  PG_PASS="$(openssl rand -hex 20)"
  PG_APP_PASS="$(openssl rand -hex 20)"
  REDIS_PASS="$(openssl rand -hex 20)"
  JWT_SECRET="$(openssl rand -hex 32)"
  ENC_KEY="$(openssl rand -hex 32)"
  MINIO_PASS="$(openssl rand -hex 20)"
  ESL_PASS="$(openssl rand -hex 16)"
  WS_SECRET="$(openssl rand -hex 24)"
  TURN_SEC="$(openssl rand -hex 24)"

  cat > "$ENV_FILE" <<EOF
ENVIRONMENT=production
DEPLOYMENT_MODE=oss
AUTH_PROVIDER=local
ENABLE_SIGNUP=true
ENABLE_MPS=false
PUBLIC_BASE_URL=${PUBLIC_URL}
BACKEND_API_ENDPOINT=${PUBLIC_URL}
UI_APP_URL=${PUBLIC_URL}
CORS_ALLOWED_ORIGINS=${PUBLIC_URL}

POSTGRES_USER=callpilot
POSTGRES_PASSWORD=${PG_PASS}
POSTGRES_DB=callpilot
POSTGRES_APP_USER=callpilot_app
POSTGRES_APP_PASSWORD=${PG_APP_PASS}
DATABASE_MIGRATION_URL=postgresql+asyncpg://callpilot:${PG_PASS}@postgres:5432/callpilot
DATABASE_URL=postgresql+asyncpg://callpilot_app:${PG_APP_PASS}@postgres:5432/callpilot

REDIS_PASSWORD=${REDIS_PASS}
REDIS_URL=redis://:${REDIS_PASS}@redis:6379/0

OSS_JWT_SECRET=${JWT_SECRET}
OSS_JWT_EXPIRY_HOURS=24
CREDENTIAL_ENCRYPTION_KEY=${ENC_KEY}

ENABLE_AWS_S3=false
MINIO_ENDPOINT=minio:9000
MINIO_PUBLIC_ENDPOINT=${PUBLIC_URL}
MINIO_ACCESS_KEY=callpilotminio
MINIO_SECRET_KEY=${MINIO_PASS}
MINIO_BUCKET=voice-audio
MINIO_SECURE=false
ENABLE_CALL_RECORDING_UPLOAD=true

FREESWITCH_ESL_HOST=freeswitch
FREESWITCH_ESL_PORT=8021
FREESWITCH_ESL_PASSWORD=${ESL_PASS}
FREESWITCH_SIP_WSS_URL=${PUBLIC_URL/http/ws}/sip-wss
TURN_SECRET=${TURN_SEC}
TELEPHONY_WS_TOKEN_SECRET=${WS_SECRET}
TELEPHONY_WS_TOKEN_ENFORCE=true
EOF
  chmod 600 "$ENV_FILE"
fi

echo "Building and starting CallPilot AI single-VM stack..."
docker compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" up -d --build

echo "Waiting for API health check..."
for _ in $(seq 1 30); do
  if curl -fsS "http://127.0.0.1:${HTTP_PORT}/api/v1/health" >/dev/null 2>&1; then
    echo "CallPilot AI is live at ${PUBLIC_URL}"
    exit 0
  fi
  sleep 2
done

echo "Stack started; check logs with: docker compose -f $COMPOSE_FILE logs -f api"
