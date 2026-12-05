# CallPilot AI — Single-VM Docker Compose Production Deployment

## Recommended VM Sizing (Up to ~50 Concurrent Calls)
- **OS:** Ubuntu 24.04 LTS (64-bit)
- **Region:** Bangladesh local DC/VPS (preferred for PDPA 2026 residency & low IPTSP SIP latency) or Singapore (~35–45ms RTT to Dhaka)
- **Specs:** 8 vCPU, 16 GB RAM, 200 GB NVMe SSD (sized for ≥180-day BTRC call recordings)
- **Open Ports:** `80/tcp`, `443/tcp`, `7443/tcp` (WSS), `3478/udp+tcp` (Coturn), `16384-16484/udp` (RTP), and `5060/udp+tcp` **restricted to licensed BD IPTSP IPs only**

## 1. Deploy in One Command
```bash
chmod +x deploy/single-vm/deploy.sh
PUBLIC_BASE_URL=https://callpilot.yourdomain.com.bd ./deploy/single-vm/deploy.sh
```
This automatically generates `api/.env` (`0600`) with cryptographically random secrets, runs `alembic upgrade head`, and starts PostgreSQL 17 + `pgvector`, Redis 7, MinIO, FastAPI, ARQ Worker, Next.js 15 UI, FreeSWITCH, Coturn, and Nginx.

## 2. Configure Voice AI, Telephony & Billing Keys from the UI
1. Register your first admin account at `https://callpilot.yourdomain.com.bd/register`.
2. Promote your operator user to `SUPER_ADMIN` in PostgreSQL once, then manage **Deepgram**, **Azure `bn-BD`**, **Google Gemini Live**, **SSLCommerz**, and **bKash** keys directly from **Settings → Environment (`.env`)** (persisted to `api/.env`, masked on read, and audit-logged).

## 3. Production Security & Backups
- **SIP Firewall:** Apply [deploy/security/sip_firewall.sh](../security/sip_firewall.sh) with your BD IPTSP carrier IPs.
- **TLS Certificates:** Place Let's Encrypt fullchain/privkey in `./certs/` and enable HTTPS listener in `nginx.conf` (or put Cloudflare/Caddy in front).
- **Daily Backups (≥180-day BTRC Retention):** Schedule [deploy/backup/pg_minio_backup.sh](../backup/pg_minio_backup.sh) via cron.
