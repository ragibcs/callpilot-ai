# Workstream H8 Plan — Production Ops, Backup/Restore Drill & OWASP Security Audit

**Status:** Awaiting User Approval  
**Target Findings:** Unproven PostgreSQL 17 + MinIO backup & disaster-recovery restore drill, nginx security headers & TLS/rate-limit verification, secret/license hygiene & dependency vulnerability audit, and single-VM operational runbook verification.

---

## 1. Root Cause & Gap Summary

1. **Unverified Backup & Restore Procedure:**
   - Although PG17 (`postgres_data`), MinIO (`minio_data`), and FreeSWITCH recordings (`freeswitch_recordings`) run on persistent Docker volumes in `deploy/single-vm/docker-compose.prod.yml`, no repeatable `backup.sh` / `restore.sh` drill has actually dumped live PG17 data and restored it into a clean database verifying row counts, Alembic revision, and non-superuser `callpilot_app` RLS policies intact.
2. **Nginx Edge Security & OWASP Hardening Unaudited:**
   - `deploy/single-vm/nginx.conf` needs inspection against OWASP baseline controls (CSP / `X-Frame-Options` / `X-Content-Type-Options` / HSTS headers on HTTPS, request body size limits for recording/KB uploads, WebSocket upgrade timeouts, and rate-limiting on `/api/v1/auth/*` login/register endpoints).
3. **Dependency, Secret & License Hygiene Audit Incomplete:**
   - Need an automated verifiable check ensuring no committed secrets in git history/working tree, zero GPL/proprietary `easycallcenter365` contamination, and an honest record of Python (`pip`/`uv`) and Node (`npm audit`) dependency findings with remediation for any actionable Critical/High issues.
4. **Operational Runbook Gap (`deploy/single-vm/RUNBOOK.md`):**
   - Operators deploying CallPilot AI in Bangladesh need step-by-step tested instructions for TLS certbot setup, Coturn public IP configuration (`external-ip`), IPTSP SIP firewall rules (`5060/tcp+udp`, `7443/tcp`, `16384-16484/udp`, `3478`, `49152-49252/udp`), backup scheduling, and log inspection.

---

## 2. Proposed Changes & Validation Steps

1. **Automated Backup & Restore Scripts + Live PG17 Restore Drill (`scripts/backup_callpilot.sh`, `scripts/restore_callpilot.sh`):**
   - Implement verified PostgreSQL `pg_dump -Fc` + MinIO `mc mirror` / `tar` archive scripts under `scripts/`.
   - Execute a real non-destructive drill: dump `callpilot` DB from `single-vm-postgres-1`, restore into an ephemeral PG17 database (`callpilot_restore_drill`), verify table row parity (`alembic_version`, `subscription_plans`, `organizations`, `users`), verify `callpilot_app` `FORCE ROW LEVEL SECURITY` works identically after restore, then drop the ephemeral drill database.
2. **Nginx & Auth Edge Security Audit (`deploy/single-vm/nginx.conf`, `api/routes/auth*.py`):**
   - Inspect `deploy/single-vm/nginx.conf` and live response headers on port `8080` (`curl -sI`), verify auth rate-limiting / brute-force guardrails and upload limits, and patch any missing headers or unsafe defaults (`server_tokens off`, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, etc.).
3. **OWASP, Secret & License Hygiene Sweep + Security Tests (`api/tests/test_h8_security_ops.py`):**
   - Scan tracked repository files for accidental private keys / tokens / forbidden `easycallcenter365` references and run `npm --prefix ui audit --audit-level=high` + Python package inspection; patch any actionable Critical/High vulnerability in direct dependencies without breaking builds.
   - Add automated security regression tests verifying HTTP security headers / CORS allowlist / unauthenticated rejection across protected routes / non-superuser PG17 privilege boundaries.
4. **Operator Deployment Runbook (`deploy/single-vm/RUNBOOK.md`):**
   - Document verified commands for TLS, Coturn `external-ip`, IPTSP SIP trunk setup, backup cron, and health checks.

---

## 3. Gate Verification Command (Post-Implementation)

```bash
# Live PG17 backup + restore drill, Nginx security header check, npm audit, and H8 security pytest
bash scripts/backup_callpilot.sh --dry-run-or-drill
curl -sI http://127.0.0.1:8080/api/v1/health
npm --prefix ui audit --audit-level=high
# Plus H8 pytest suite against PG17 callpilot_app
```

Waiting for your `approve` to begin H8 implementation.
