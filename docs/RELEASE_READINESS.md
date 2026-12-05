# CallPilot AI — Release Readiness Sign-Off

**Date:** 2026-12-06 (`Asia/Dhaka`)  
**Branch:** `feat/production-hardening`  
**Status:** **Software Hardening Complete (H0–H9 Passed)** · External Operator Carrier/Gateway Provisioning Required Prior to Public Cutover

---

## 1. Verified Hardening Matrix (H1–H9)

| Workstream | Control Verified | Evidence |
|---|---|---|
| **H1 Tenant Isolation** | Non-superuser `callpilot_app` runtime DB role, single Alembic head (`c9d10e1f2a3b`), fail-closed `FORCE ROW LEVEL SECURITY` across all 49 tenant/child tables, cross-tenant Redis/MinIO/FreeSWITCH scoping | [`docs/evidence/H1.md`](evidence/H1.md) |
| **H2 Call Control & ESL** | Strict call ownership lookup (fail-closed `404`), ESL argument validation rejecting injection payloads (`422`), live TCP framing & reconnect handling, HTTP `502` error surfacing | [`docs/evidence/H2.md`](evidence/H2.md) |
| **H3 Outbound Compliance** | Server-side DND & PDPA opt-in consent check before dial (no bypass), configurable `Asia/Dhaka` calling hours with automatic `scheduled_for` deferral, fail-closed quota (`402`), audit logging | [`docs/evidence/H3.md`](evidence/H3.md) |
| **H4 Billing & MPS Removal** | `ENABLE_MPS=False` locked (`410 Gone`), `subscription_plans` seeded in PG17 (`c9d10e1f2a3b`), real bKash Execute/Query verification, SSLCommerz pending-TX + signature/amount verification, idempotent webhooks | [`docs/evidence/H4.md`](evidence/H4.md) |
| **H5 CI & Test Suites** | `.github/workflows/ci.yml` enforcing license hygiene, Alembic single-head, PG17 non-superuser RLS, backend & UI gates | [`docs/evidence/H5.md`](evidence/H5.md) |
| **H6 Telephony & Voice Stack** | 11-service `--profile telephony` Compose stack, FreeSWITCH `v1.11.4` + `mod_audio_stream`, Coturn `4.8.0` UDP STUN + HMAC `/api/v1/turn/credentials`, loopback `callpilot_disclosure.lua` -> `esl-listener` -> MinIO `RIFF` WAV -> 180d BTRC CDR & signed `/recording-url` | [`docs/evidence/H6.md`](evidence/H6.md) |
| **H7 UI, i18n & Demo Seed** | Persistent `EN`/`BN` `I18nProvider` + `:lang(bn)` `line-height: 1.6`, WCAG 2.1 AA skip link/landmarks, `(workspace)/layout.tsx` `SipProvider`, loading/empty/error states, idempotent [`scripts/seed_callpilot_demo.py`](../scripts/seed_callpilot_demo.py) | [`docs/evidence/H7.md`](evidence/H7.md) |
| **H8 Ops, Backup & Security** | Live PG17 `pg_dump -Fc` -> `callpilot_restore_drill` clean restore (`c9d10e1f2a3b\|3\|1\|1\|49` + `callpilot_app` RLS parity), MinIO manifest snapshot, hardened Nginx headers (`server_tokens off`, `Permissions-Policy`, `COOP`, `/api/v1/auth/` `429` rate limit), [`deploy/single-vm/RUNBOOK.md`](../deploy/single-vm/RUNBOOK.md) | [`docs/evidence/H8.md`](evidence/H8.md) |
| **H9 Final Gate** | Consolidated verification run: **273/273** backend tests (`32` suites) + **682/682** Vitest tests (`95/95` files) + ESLint (`0` errors) + `tsc` (`0` errors) + `next build` (`52/52` routes) + live Compose stack | [`docs/evidence/H9.md`](evidence/H9.md) |

---

## 2. Explicit Pre-Launch Operator Prerequisites (External Systems)

The following external credentials and infrastructure configuration are intentionally outside repository source control and must be completed by the deployment operator before handling live subscriber traffic:

1. **Licensed BD IPTSP SIP Carrier Trunk:** Provision carrier SIP host/auth credentials in Settings -> Telephony & SIP and restrict UDP/TCP `5060` using [`deploy/security/sip_firewall.sh`](../deploy/security/sip_firewall.sh). *(Unconfigured locally; live external PSTN termination was not run.)*
2. **Commercial Speech & LLM API Keys:** Provision `DEEPGRAM_API_KEY`, `AZURE_SPEECH_KEY` (`bn-BD`), `OPENAI_API_KEY` / `GEMINI_API_KEY` in Settings -> Environment (`.env`). *(Commercial Bangla STT/LLM/TTS latency measurements await operator keys.)*
3. **Payment Gateway Merchant Keys:** Configure SSLCommerz Store ID/Password and bKash merchant/sandbox credentials in Settings -> Environment (`.env`) and execute a sandbox test transaction on the target staging domain.
4. **TLS Certificates & Public Coturn NAT IP:** Place Let's Encrypt certificates in `certs/` behind Nginx/HTTPS, set `external-ip=<PUBLIC_IP>/<PRIVATE_IP>` in [`deploy/single-vm/turnserver.conf`](../deploy/single-vm/turnserver.conf), and set `TURN_HOST` to your production domain.
5. **Connected Dependency Audit:** Run `npm --prefix ui audit --audit-level=high` and container image scanning in CI with outbound registry access.
