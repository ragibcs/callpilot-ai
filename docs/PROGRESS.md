# CallPilot AI — Engineering Progress Log

**Last Updated:** 2026-12-05 (`H5 Test/Build/CI Complete — H6 Pending Plan Approval`)

> **Honesty & Hardening Notice:** Initial Phase 1–7 summaries previously overstated runtime readiness. Per `.agents/AGENTS.md` hardening rules, every item below reflects live verification results recorded in [`docs/evidence/`](evidence/).

## Current Verified Baseline (Through H5)
- **Clean Postgres 17 Migrations & RLS:** **PASS** — `alembic -c api/alembic.ini heads` reports 1 head (`c9d10e1f2a3b`); all 49 tenant/child tables enforce fail-closed `FORCE ROW LEVEL SECURITY`; runtime app connects as non-superuser `callpilot_app`; `subscription_plans` seeded in DB.
- **Single-VM Docker Stack (`deploy/single-vm/`):** `postgres`, `redis`, `minio`, `api`, `worker`, `ui`, `nginx` are up and `/api/v1/health` returns HTTP 200; `freeswitch`, `coturn`, `esl-listener`, and `campaign-orchestrator` live telephony profile validation is scheduled next in **H6**.
- **Backend Automated Gates (Python 3.13 Container + Live PG17 + Redis):** **PASS (266/266 across 29 suites)** — `143/143` across H1–H4, Hardening, Phase 1–7, `test_db_layer_boundary`, `test_telephony_routes`, `test_public_agent_routes`, `test_campaign_outbound_capacity`, `test_campaign_traffic_split`, plus `123/123` across PG17 (`callpilot_pytest`) & Redis integration suites (`test_knowledge_base_content_edit`, `test_campaign_call_dispatcher`, `test_campaign_stale_dispatch_recovery`, `test_campaign_traffic_split_db`, `test_circuit_breaker_redis`, etc.). *(Legacy upstream Dograh Pipecat-fork tests requiring stripped `pipecat.tests.mock_transport` or retired MPS internals are documented honestly in [`docs/evidence/H5.md`](evidence/H5.md).)*
- **Frontend UI Automated Gates (`ui/`):** **PASS** — `npm run lint` (`0` errors), `tsc --noEmit` (`0` errors), `vitest` (`94/94` files, `680/680` tests), and `npm run build` (`52/52` routes).
- **CI Pipeline:** Added `.github/workflows/ci.yml` enforcing license hygiene, Alembic single-head, PG17 non-superuser RLS, 266 backend tests, and all 4 UI gates.

## Known Failing Gates & Open Critical/High Defects (Blocking Release)
1. **High — Unproven Live Telephony, Sandbox Payment & Backup Drill:** No live FreeSWITCH + IPTSP SIP call, Bangla audio eval with live keys, live sandbox SSLCommerz/bKash checkout smoke, or backup restore drill has been executed yet (scheduled for **H6** and **H8**).

## Workstream Plan
- [x] **H0** Reality check baseline ([`docs/evidence/H0.md`](evidence/H0.md))
- [x] **H1** Tenant isolation & data safety (C1 + H5 org ID decision) ([`docs/evidence/H1.md`](evidence/H1.md))
- [x] **H2** Call control & ESL security/reliability (C2 + H1-ESL) ([`docs/evidence/H2.md`](evidence/H2.md))
- [x] **H3** Compliance: DND, consent, hours, quota (C3) ([`docs/evidence/H3.md`](evidence/H3.md))
- [x] **H4** Billing correctness & MPS removal (C4, H4, H5) ([`docs/evidence/H4.md`](evidence/H4.md))
- [x] **H5** Full test suite, UI test/lint/build fixes & GitHub Actions CI ([`docs/evidence/H5.md`](evidence/H5.md))
- [ ] **H6** Live voice & BD IPTSP telephony validation — *Plan awaiting approval*
- [ ] **H7** Product completeness, i18n, WCAG 2.1 AA & demo seed
- [ ] **H8** Production ops, backups/restore drill & OWASP security
- [ ] **H9** Market readiness & Release Readiness Sign-off
