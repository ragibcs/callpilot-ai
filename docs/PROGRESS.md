# CallPilot AI — Engineering Progress Log

**Last Updated:** 2026-12-05 (`H3 Compliance Complete — H4 Pending Plan Approval`)

> **Honesty & Hardening Notice:** Initial Phase 1–7 summaries previously overstated runtime readiness. Per `.agents/AGENTS.md` hardening rules, every item below reflects live verification results recorded in [`docs/evidence/`](evidence/).

## Current Verified Baseline (Through H3)
- **Clean Postgres 17 Migrations & RLS:** **PASS** — `alembic -c api/alembic.ini heads` reports 1 head (`c8b08f7e8a08`); all 49 tenant/child tables enforce fail-closed `FORCE ROW LEVEL SECURITY`; runtime app connects as non-superuser `callpilot_app`.
- **Single-VM Docker Stack (`deploy/single-vm/`):** `postgres`, `redis`, `minio`, `api`, `worker`, `ui`, `nginx` are up and `/api/v1/health` returns HTTP 200; `freeswitch`, `coturn`, `esl-listener`, and `campaign-orchestrator` are not yet verified against a live SIP trunk (scheduled for H6/H8).
- **Targeted CallPilot + Live PG17 + H1/H2/H3 Gate Tests:** **PASS (38/38)** in Python 3.13 container gate across `test_h3_compliance_dial_guard.py`, `test_h1_tenant_isolation_pg.py`, `test_h2_call_control_esl.py`, `test_phase1_foundation.py`, `test_phase4_crm_kb_campaigns.py`, and `test_hardening_integration.py` (with real PostgreSQL 17 non-superuser `callpilot_app` verified).

## Known Failing Gates & Open Critical/High Defects (Blocking Release)
1. **C4 (Critical — Billing/bKash Correctness):** bKash flow lacks server-side pending TX + Execute/Query Payment verification; plans are still read from hardcoded `PLANS` dict instead of `subscription_plans` table.
2. **High — Broken Full Test/Build Gates:** Host `.venv` hits 276 pytest collection errors (`No module named 'loudness'`), and legacy Dograh route/campaign tests need H3 compliance fixture stubs; `ui/` `npm run lint` and `npm run build` fail on `SipProvider.test.tsx` import sort; `vitest` and `tsc` fail on 3 moved/legacy test files (`campaign-retry-form.test.tsx`, `superadmin/page.test.tsx`, `tools/config.test.ts`, `reports/page.csv.test.tsx`).
3. **High — MPS Remnants & Unproven Live Telephony:** MPS references remain across legacy service files; no live IPTSP SIP call, Bangla audio eval with live keys, sandbox payment, or backup restore drill has been run.

## Workstream Plan
- [x] **H0** Reality check baseline ([`docs/evidence/H0.md`](evidence/H0.md))
- [x] **H1** Tenant isolation & data safety (C1 + H5 org ID decision) ([`docs/evidence/H1.md`](evidence/H1.md))
- [x] **H2** Call control & ESL security/reliability (C2 + H1-ESL) ([`docs/evidence/H2.md`](evidence/H2.md))
- [x] **H3** Compliance: DND, consent, hours, quota (C3) ([`docs/evidence/H3.md`](evidence/H3.md))
- [ ] **H4** Billing correctness & MPS removal (C4, H4, H5) — *Plan awaiting approval*
- [ ] **H5** Full test suite, UI test/lint/build fixes & GitHub Actions CI
- [ ] **H6** Live voice & BD IPTSP telephony validation
- [ ] **H7** Product completeness, i18n, WCAG 2.1 AA & demo seed
- [ ] **H8** Production ops, backups/restore drill & OWASP security
- [ ] **H9** Market readiness & Release Readiness Sign-off
