# CallPilot AI — Engineering Progress Log

**Last Updated:** 2026-12-05 (`H0 Reality Check Baseline`)

> **Honesty & Hardening Notice:** Initial Phase 1–7 summaries previously overstated runtime readiness. Per `.agents/AGENTS.md` hardening rules, every item below reflects live verification results recorded in [`docs/evidence/H0.md`](evidence/H0.md).

## Current Verified Baseline (H0)
- **Clean Postgres 17 Migrations:** **PASS** — `alembic -c api/alembic.ini heads` reports 1 head (`c7a07f6e7a07`), and `upgrade head` succeeded on a fresh empty PostgreSQL 17 + pgvector database.
- **Single-VM Docker Stack (`deploy/single-vm/`):** `postgres`, `redis`, `minio`, `api`, `worker`, `ui`, `nginx` are up and `/api/v1/health` returns HTTP 200; `freeswitch`, `coturn`, `esl-listener`, and `campaign-orchestrator` are not yet verified live.
- **Targeted CallPilot Backend Tests:** **PASS (42/42)** across `test_phase1_foundation.py`..`test_phase7_production_gate.py`, `test_hardening_integration.py`, `test_env_settings.py`, `test_production_db_integration.py`.

## Known Failing Gates & Open Critical/High Defects (Blocking Release)
1. **C2 (Critical — Cross-Tenant Call Control & ESL Injection):** `/api/v1/cc/*` call control endpoints do not verify `call_uuid` tenant ownership or validate ESL arguments.
2. **C3 (Critical — Compliance Guard Bypass):** `routes/telephony.py` & `routes/public_agent.py` call `provider.initiate_call` without `dial_guard`/quota enforcement; out-of-hours contacts fail instead of deferring; missing subscription fails open.
3. **C4 (Critical — Billing/bKash Correctness):** bKash flow lacks server-side pending TX + Execute/Query Payment verification; plans are still read from hardcoded `PLANS` dict instead of `subscription_plans` table.
4. **High — Broken Full Test/Build Gates:** Host `.venv` hits 276 pytest collection errors (`No module named 'loudness'`); `ui/` `npm run lint` and `npm run build` fail on `SipProvider.test.tsx` import sort; `vitest` and `tsc` fail on 3 moved/legacy test files (`campaign-retry-form.test.tsx`, `superadmin/page.test.tsx`, `tools/config.test.ts`, `reports/page.csv.test.tsx`).
5. **High — ESL Client, MPS Remnants & Unproven Telephony:** `FreeSWITCHESLClient` is one-shot without reply parsing; 103 MPS references remain; no live IPTSP SIP call, Bangla audio eval with live keys, sandbox payment, or backup restore drill has been run.

## Workstream Plan
- [x] **H0** Reality check baseline ([`docs/evidence/H0.md`](evidence/H0.md))
- [x] **H1** Tenant isolation & data safety (C1 + H5 org ID decision) ([`docs/evidence/H1.md`](evidence/H1.md))
- [ ] **H2** Call control & ESL (C2, H1) — *Plan awaiting approval*
- [ ] **H3** Compliance: DND, consent, hours, quota (C3)
- [ ] **H4** Billing correctness & MPS removal (C4, H4, H5)
- [ ] **H5** Full test suite, UI test/lint/build fixes & GitHub Actions CI
- [ ] **H6** Live voice & BD IPTSP telephony validation
- [ ] **H7** Product completeness, i18n, WCAG 2.1 AA & demo seed
- [ ] **H8** Production ops, backups/restore drill & OWASP security
- [ ] **H9** Market readiness & Release Readiness Sign-off
