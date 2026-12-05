# CallPilot AI — Engineering Progress Log

**Last Updated:** 2026-12-06 (`H8 Production Ops, Backup/Restore Drill & OWASP Security Complete — H9 Pending Plan Approval`)

> **Honesty & Hardening Notice:** Initial Phase 1–7 summaries previously overstated runtime readiness. Per `.agents/AGENTS.md` hardening rules, every item below reflects live verification results recorded in [`docs/evidence/`](evidence/).

## Current Verified Baseline (Through H8)
- **Clean Postgres 17 Migrations & RLS:** **PASS** — `alembic -c api/alembic.ini heads` reports 1 head (`c9d10e1f2a3b`); all 49 tenant/child tables enforce fail-closed `FORCE ROW LEVEL SECURITY`; runtime app connects as non-superuser `callpilot_app`; `subscription_plans` seeded in DB.
- **Full Single-VM + Telephony Docker Stack (`deploy/single-vm/`):** **PASS (11 long-running services + `migrate`)** — `postgres`, `redis`, `minio`, `api`, `worker`, `campaign-orchestrator`, `esl-listener`, `freeswitch` (`v1.11.4`, `mod_audio_stream`, `disclosure_bn.wav`/`disclosure_en.wav`), `coturn` (`4.8.0`), `ui`, and hardened `nginx` are up; `/api/v1/health`, `/login`, all 10 authenticated workspace routes, and `/api/v1/superadmin/health` pass.
- **Live FreeSWITCH Loopback Recording -> ESL -> MinIO -> PG17 CDR Pipeline:** **PASS** — Verified in [`docs/evidence/H6.md`](evidence/H6.md).
- **UI Completeness, EN/BN i18n, WCAG 2.1 AA, Persistent Softphone & Demo Seed:** **PASS** — `eslint` (`0` errors), `tsc --noEmit` (`0` errors), `vitest` (`95/95` files, `682/682` tests), `next build` (`52/52` routes), and idempotent `scripts/seed_callpilot_demo.py` verified ([`docs/evidence/H7.md`](evidence/H7.md)).
- **Production Ops, PG17 Backup/Restore Drill & OWASP Hardening:** **PASS** — Real PG17 dump (`317,849` bytes, SHA-256 verified) -> clean `callpilot_restore_drill` restore (`c9d10e1f2a3b|3|1|1|49` parity + `callpilot_app` fail-closed RLS intact); hardened `nginx.conf` (`server_tokens off`, OWASP headers, `/api/v1/auth/` `429` rate limiting); `deploy/single-vm/RUNBOOK.md`; `31/31` H8+H1–H4 PG17 tests passed ([`docs/evidence/H8.md`](evidence/H8.md)).

## Remaining Gaps & External Operator Prerequisites (Tracked for H9 Sign-Off)
1. **H9 — Market Readiness & Final Release Gate Sign-Off:** Run final end-to-end automated regression gate (`backend` + `UI` + live stack health), publish `docs/RELEASE_READINESS.md` with honest operator launch prerequisites (`IPTSP SIP carrier credentials`, `Deepgram/Azure/Gemini keys`, `SSLCommerz/bKash sandbox/prod credentials`, `Let's Encrypt TLS` & `npm audit` in connected CI).

## Workstream Plan
- [x] **H0** Reality check baseline ([`docs/evidence/H0.md`](evidence/H0.md))
- [x] **H1** Tenant isolation & data safety (C1 + H5 org ID decision) ([`docs/evidence/H1.md`](evidence/H1.md))
- [x] **H2** Call control & ESL security/reliability (C2 + H1-ESL) ([`docs/evidence/H2.md`](evidence/H2.md))
- [x] **H3** Compliance: DND, consent, hours, quota (C3) ([`docs/evidence/H3.md`](evidence/H3.md))
- [x] **H4** Billing correctness & MPS removal (C4, H4, H5) ([`docs/evidence/H4.md`](evidence/H4.md))
- [x] **H5** Full test suite, UI test/lint/build fixes & GitHub Actions CI ([`docs/evidence/H5.md`](evidence/H5.md))
- [x] **H6** Live voice & BD IPTSP telephony validation ([`docs/evidence/H6.md`](evidence/H6.md))
- [x] **H7** Product completeness, i18n, WCAG 2.1 AA & demo seed ([`docs/evidence/H7.md`](evidence/H7.md))
- [x] **H8** Production ops, backups/restore drill & OWASP security ([`docs/evidence/H8.md`](evidence/H8.md))
- [ ] **H9** Market readiness & Release Readiness Sign-off — *Plan awaiting approval*
