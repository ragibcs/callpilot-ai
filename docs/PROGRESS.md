# CallPilot AI — Engineering Progress Log

**Last Updated:** 2026-12-06 (`H7 Product Completeness, i18n, WCAG & Demo Seed Complete — H8 Pending Plan Approval`)

> **Honesty & Hardening Notice:** Initial Phase 1–7 summaries previously overstated runtime readiness. Per `.agents/AGENTS.md` hardening rules, every item below reflects live verification results recorded in [`docs/evidence/`](evidence/).

## Current Verified Baseline (Through H7)
- **Clean Postgres 17 Migrations & RLS:** **PASS** — `alembic -c api/alembic.ini heads` reports 1 head (`c9d10e1f2a3b`); all 49 tenant/child tables enforce fail-closed `FORCE ROW LEVEL SECURITY`; runtime app connects as non-superuser `callpilot_app`; `subscription_plans` seeded in DB.
- **Full Single-VM + Telephony Docker Stack (`deploy/single-vm/`):** **PASS (11 long-running services + `migrate`)** — `postgres`, `redis`, `minio`, `api`, `worker`, `campaign-orchestrator`, `esl-listener`, `freeswitch` (`v1.11.4`, `mod_audio_stream`, `disclosure_bn.wav`/`disclosure_en.wav`), `coturn` (`4.8.0`), rebuilt `ui`, and `nginx` are up; `/api/v1/health` (`turn_enabled: true`) and all 10 authenticated workspace UI pages + 7 workspace API routes return HTTP 200; `/api/v1/superadmin/health` reports `postgres`, `redis`, `minio`, `freeswitch_esl` all `"healthy"` (`mps_disabled: true`).
- **Live FreeSWITCH Loopback Recording -> ESL -> MinIO -> PG17 CDR Pipeline:** **PASS** — Verified in [`docs/evidence/H6.md`](evidence/H6.md).
- **UI Completeness, EN/BN i18n, WCAG 2.1 AA, Persistent Softphone & Demo Seed:** **PASS** — `eslint` (`0` errors), `tsc --noEmit` (`0` errors), `vitest` (`95/95` files, `682/682` tests), `next build` (`52/52` routes), and `14/14` H7/PG17 backend tests including idempotent `scripts/seed_callpilot_demo.py`.
- **Backend Automated Gates:** **PASS (266/266 H5 core+PG17 suites + 4 H6 tests + 1 H7 PG17 demo-seed test)** *(Legacy upstream Dograh Pipecat-fork tests requiring stripped `pipecat.tests.mock_transport` or retired MPS internals remain excluded as documented in [`docs/evidence/H5.md`](evidence/H5.md).)*

## Remaining Gaps & External Dependencies
1. **H8 — Production Ops, Backup/Restore Drill & OWASP Security Audit:** Backup/restore drill (PG17 `pg_dump` -> clean DB restore verification), security headers / rate-limit / dependency & secret hygiene audit, and production ops runbooks/scripts have not yet been executed.
2. **External Operator Credentials Needed for Live Carrier & Commercial Speech Eval:** External BD IPTSP SIP trunk credentials and live STT/TTS/LLM provider API keys (`DEEPGRAM_API_KEY`, `AZURE_SPEECH_KEY`, etc.) remain absent from local `api/.env` (documented in [`docs/evidence/H6.md`](evidence/H6.md)).

## Workstream Plan
- [x] **H0** Reality check baseline ([`docs/evidence/H0.md`](evidence/H0.md))
- [x] **H1** Tenant isolation & data safety (C1 + H5 org ID decision) ([`docs/evidence/H1.md`](evidence/H1.md))
- [x] **H2** Call control & ESL security/reliability (C2 + H1-ESL) ([`docs/evidence/H2.md`](evidence/H2.md))
- [x] **H3** Compliance: DND, consent, hours, quota (C3) ([`docs/evidence/H3.md`](evidence/H3.md))
- [x] **H4** Billing correctness & MPS removal (C4, H4, H5) ([`docs/evidence/H4.md`](evidence/H4.md))
- [x] **H5** Full test suite, UI test/lint/build fixes & GitHub Actions CI ([`docs/evidence/H5.md`](evidence/H5.md))
- [x] **H6** Live voice & BD IPTSP telephony validation ([`docs/evidence/H6.md`](evidence/H6.md))
- [x] **H7** Product completeness, i18n, WCAG 2.1 AA & demo seed ([`docs/evidence/H7.md`](evidence/H7.md))
- [ ] **H8** Production ops, backups/restore drill & OWASP security — *Plan awaiting approval*
- [ ] **H9** Market readiness & Release Readiness Sign-off
