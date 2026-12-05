# CallPilot AI — Single-VM Production Operations Runbook

## 1. Pre-Flight Requirements
- **OS:** Ubuntu 24.04 LTS (`x86_64`), 8 vCPU, 16 GB RAM, 200+ GB NVMe SSD.
- **Timezone:** `Asia/Dhaka` (`UTC+06:00`).
- **Required Ports:**
  - `80/tcp`, `443/tcp`: Nginx ingress (TLS termination recommended via upstream reverse proxy/Certbot).
  - `5060/udp+tcp`: FreeSWITCH external SIP profile (**MUST** be restricted to your licensed Bangladesh IPTSP carrier IPs).
  - `7443/tcp`: FreeSWITCH SIP over WebSocket (browser agent softphone).
  - `16384-16484/udp`: FreeSWITCH RTP media (must match `FS_RTP_START_PORT`/`FS_RTP_END_PORT` in `docker-compose.prod.yml`).
  - `3478/udp+tcp`, `5349/tcp`, `49152-49252/udp`: Coturn STUN/TURN media relay.
  - **BLOCKED externally:** `8021/tcp` (FreeSWITCH ESL), `5432/tcp` (PostgreSQL), `6379/tcp` (Redis), `9000/tcp` (MinIO).

## 2. Deployment & Telephony Startup
```bash
# Build API image once (shared across migrate, api, worker, campaign-orchestrator, esl-listener)
docker compose -f deploy/single-vm/docker-compose.prod.yml --env-file api/.env build api

# Build FreeSWITCH & UI images and start the full telephony stack
docker compose -f deploy/single-vm/docker-compose.prod.yml --env-file api/.env --profile telephony up -d --build
```

## 3. Coturn Public IP & NAT Configuration
On a cloud VM behind 1:1 NAT, add `external-ip=<PUBLIC_IP>/<PRIVATE_IP>` to `deploy/single-vm/turnserver.conf` and verify `ENABLE_COTURN=true`, `TURN_HOST=<your.domain>`, and strong `TURN_SECRET` in `api/.env`, then recreate `coturn` and `api`.

## 4. SIP Firewall Hardening
Apply the BD IPTSP carrier allowlist on the VM host before exposing UDP/TCP `5060`:
```bash
IPTSP_ALLOWLIST="<CARRIER_SIP_IP_1> <CARRIER_SIP_IP_2>" ./deploy/security/sip_firewall.sh
```

## 5. Health & Monitoring Checks
- Public API health: `curl -sf http://127.0.0.1:8080/api/v1/health`
- Superadmin deep probe (`postgres`, `redis`, `minio`, `freeswitch_esl`): `GET /api/v1/superadmin/health`
- FreeSWITCH CLI status:
  ```bash
  ESL_PW=$(grep '^FREESWITCH_ESL_PASSWORD=' api/.env | cut -d= -f2-)
  docker exec single-vm-freeswitch-1 /usr/local/freeswitch/bin/fs_cli -H 127.0.0.1 -P 8021 -p "$ESL_PW" -x "status"
  ```

## 6. Daily Backups & Monthly Restore Drill (BTRC >=180-Day Retention)
Schedule [`deploy/backup/pg_minio_backup.sh`](../backup/pg_minio_backup.sh) via systemd timer or cron:
```bash
# Daily backup (PG17 custom dump + SHA-256 + MinIO manifest snapshot)
BACKUP_DIR=/var/backups/callpilot ./deploy/backup/pg_minio_backup.sh backup

# Clean restore drill into ephemeral callpilot_restore_drill DB (verifies 49 FORCE RLS tables)
BACKUP_DIR=/var/backups/callpilot ./deploy/backup/pg_minio_backup.sh restore-drill
```

## 7. Secret Rotation
- Never commit `api/.env` (kept `0600` on host).
- Rotating `OSS_JWT_SECRET` invalidates existing session JWTs across `api`.
- Rotating `CREDENTIAL_ENCRYPTION_KEY` requires re-encrypting existing rows in `iptsp_trunks.encrypted_password` and `organization_configurations` before replacing the key.
