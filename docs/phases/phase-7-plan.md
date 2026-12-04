# Phase 7 Plan — Production Readiness & MVP Release Gate

**Phase:** 7 of 7  
**Branch:** `feat/phase-7-production-readiness`  
**Status:** Implementing

## Scope
1. **Security & SIP Firewall:** `deploy/security/sip_firewall.sh` (IPTSP IP allowlist on 5060, ESL 8021 loopback/private-only) + automated RLS & secret-hygiene tests.
2. **Backups & Restore Drill:** `deploy/backup/pg_minio_backup.sh` (automated daily Postgres + MinIO backup with 180-day+ retention and restore verification mode).
3. **Observability Alerts:** `deploy/observability/callpilot-alerts.yaml` (Prometheus alerting rules for latency >1.2s, ESL down, circuit breaker, 5xx errors).
4. **Concurrency Load Harness:** `scripts/load_test_sip_ai.py` (50–100 concurrent call session load verifier).
5. **MVP Release Gate Sign-off:** `api/tests/test_phase7_production_gate.py` + `docs/MVP_RELEASE_GATE_CHECKLIST.md` (Section 22 items 1–7).
