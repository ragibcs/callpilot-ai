# CallPilot AI — Engineering Progress Log

**Last Updated:** 2026-12-05 (`H6 Live Voice & Telephony Stack Validated — H7 Pending Plan Approval`)

> **Honesty & Hardening Notice:** Initial Phase 1–7 summaries previously overstated runtime readiness. Per `.agents/AGENTS.md` hardening rules, every item below reflects live verification results recorded in [`docs/evidence/`](evidence/).

## Current Verified Baseline (Through H6)
- **Clean Postgres 17 Migrations & RLS:** **PASS** — `alembic -c api/alembic.ini heads` reports 1 head (`c9d10e1f2a3b`); all 49 tenant/child tables enforce fail-closed `FORCE ROW LEVEL SECURITY`; runtime app connects as non-superuser `callpilot_app`; `subscription_plans` seeded in DB.
- **Full Single-VM + Telephony Docker Stack (`deploy/single-vm/`):** **PASS (11 long-running services + `migrate`)** — `postgres`, `redis`, `minio`, `api`, `worker`, `campaign-orchestrator` (fixed entrypoint), `esl-listener`, `freeswitch` (`v1.11.4`, `mod_audio_stream` loaded, `disclosure_bn.wav`/`disclosure_en.wav`), `coturn` (`4.8.0`), `ui`, and `nginx` are up; `/api/v1/health` (`turn_enabled: true`) returns 200 on port `8080`; `/api/v1/superadmin/health` reports `postgres`, `redis`, `minio`, `freeswitch_esl` all `"healthy"` (`mps_disabled: true`).
- **Live FreeSWITCH Loopback Recording -> ESL -> MinIO -> PG17 CDR Pipeline:** **PASS** — Loopback originate through `callpilot_disclosure.lua` -> `esl-listener` uploaded `16,684`-byte `RIFF` WAV to MinIO (`voice-audio`), persisted 180-day CDR row, and served signed URL (`GET /api/v1/calls/{uuid}/recording-url` 200); live Coturn STUN Binding (`3478`) & `/api/v1/turn/credentials` HMAC-SHA1 verified; 24/24 H6/telephony/PG17 tests passed.
- **Backend Automated Gates (Python 3.13 Container + Live PG17 + Redis):** **PASS (266/266 across 29 H5 suites + 4 H6 tests)** *(Legacy upstream Dograh Pipecat-fork tests requiring stripped `pipecat.tests.mock_transport` or retired MPS internals remain excluded as documented in [`docs/evidence/H5.md`](evidence/H5.md).)*
- **Frontend UI Automated Gates (`ui/`):** **PASS** — `npm run lint` (`0` errors), `tsc --noEmit` (`0` errors), `vitest` (`94/94` files, `680/680` tests), and `npm run build` (`52/52` routes).

## Remaining Gaps & External Dependencies
1. **H7 — UI Completeness, Real EN/BN i18n, WCAG 2.1 AA, Persistent `(workspace)` Softphone & Demo Seed:** `CallPilotAppShell.tsx` locale toggle (`EN`/`BN`) is local-only state without a shared translation dictionary; `ui/src/app/(workspace)/layout.tsx` does not directly mount `SipProvider`; KB/Contact-Center routes showed 404/polish gaps in live browser traffic; standalone idempotent BD demo seed script is not yet implemented.
2. **H8 — Production Ops, Backup/Restore Drill & OWASP Scan:** Not yet executed.
3. **External Operator Credentials Needed for PSTN Carrier & Commercial Speech Eval:** External BD IPTSP SIP trunk credentials and live STT/TTS/LLM provider API keys (`DEEPGRAM_API_KEY`, `AZURE_SPEECH_KEY`, etc.) are not present in local `api/.env` (documented honestly in [`docs/evidence/H6.md`](evidence/H6.md)).

## Workstream Plan
- [x] **H0** Reality check baseline ([`docs/evidence/H0.md`](evidence/H0.md))
- [x] **H1** Tenant isolation & data safety (C1 + H5 org ID decision) ([`docs/evidence/H1.md`](evidence/H1.md))
- [x] **H2** Call control & ESL security/reliability (C2 + H1-ESL) ([`docs/evidence/H2.md`](evidence/H2.md))
- [x] **H3** Compliance: DND, consent, hours, quota (C3) ([`docs/evidence/H3.md`](evidence/H3.md))
- [x] **H4** Billing correctness & MPS removal (C4, H4, H5) ([`docs/evidence/H4.md`](evidence/H4.md))
- [x] **H5** Full test suite, UI test/lint/build fixes & GitHub Actions CI ([`docs/evidence/H5.md`](evidence/H5.md))
- [x] **H6** Live voice & BD IPTSP telephony validation ([`docs/evidence/H6.md`](evidence/H6.md))
- [ ] **H7** Product completeness, i18n, WCAG 2.1 AA & demo seed — *Plan awaiting approval*
- [ ] **H8** Production ops, backups/restore drill & OWASP security
- [ ] **H9** Market readiness & Release Readiness Sign-off
