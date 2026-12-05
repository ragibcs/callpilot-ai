# CallPilot AI

Multi-tenant **AI Voice Calling + Human Contact Center SaaS** built for Bangladesh (`bn-BD` Bangla, English, and Banglish) with PostgreSQL 17 Row-Level Security, FreeSWITCH + `mod_audio_stream` + Coturn WebRTC telephony, DND/PDPA outbound compliance gates, 180-day BTRC call recording retention, and local BDT (`৳`) / SSLCommerz / bKash billing.

---

## Architecture Overview

| Layer | Technology Stack |
|---|---|
| **Backend API & Worker** | FastAPI (Python 3.13), SQLAlchemy 2 Async, Alembic, ARQ + Redis 7 |
| **Voice AI Pipeline** | Pipecat Core (`api/services/pipecat`), Bangla STT/LLM/TTS adapters, FreeSWITCH ESL (`api/services/voice/`) |
| **Telephony & WebRTC Edge** | FreeSWITCH v1.11.4 + `mod_audio_stream` + Lua disclosure (`telephony/freeswitch/`), Coturn 4.8.0 STUN/TURN |
| **Database & Storage** | PostgreSQL 17 + `pgvector` (non-superuser `callpilot_app` + `FORCE ROW LEVEL SECURITY` on 49 tables), MinIO S3 (`voice-audio`) |
| **Frontend Workspace** | Next.js 15, React 19, TypeScript, Tailwind CSS, `sip.js` persistent WebRTC softphone, `EN \| বাংলা` (`Hind Siliguri`) i18n |
| **Ingress & Ops** | Nginx (`server_tokens off`, auth rate limiting, OWASP headers), Prometheus/Grafana configs, Helm chart (`deploy/helm/callpilot/`) |

---

## Repository Structure

```text
callpilot-ai/
├── api/                        # FastAPI backend, Alembic migrations, services, and pytest suites
│   ├── alembic/versions/       # PostgreSQL 17 migrations & FORCE RLS policies (head: c9d10e1f2a3b)
│   ├── db/                     # Tenant-scoped SQLAlchemy repositories (non-superuser callpilot_app)
│   ├── routes/                 # RBAC-enforced REST, WebRTC, SSE, telephony, billing & admin routes
│   ├── services/               # Voice ESL, Pipecat runtime, CRM memory, KB parser, dial guard, billing
│   └── tests/                  # Automated unit, RLS, ESL, compliance, billing & integration suites
├── ui/                         # Next.js 15 frontend workspace + Vitest suite
│   ├── src/app/(auth)/         # Login, register, forgot/reset password, onboarding
│   ├── src/app/(workspace)/    # Dashboard, Live Contact Center, Calls, Agents, KB, Campaigns, CRM, Analytics, Settings, Super Admin
│   ├── src/components/         # CallPilotAppShell, persistent SipProvider softphone, workflow canvas UI
│   └── src/lib/                # RBAC nav matrix, EN/BN i18n provider, typed API helpers
├── telephony/freeswitch/       # Standalone FreeSWITCH v1.11.4 source build, mod_audio_stream, Lua disclosure & bn/en WAVs
├── deploy/
│   ├── single-vm/              # Single-VM Docker Compose stack, Nginx hardened edge config, Coturn & RUNBOOK.md
│   ├── backup/                 # PG17 pg_dump/pg_restore drill + MinIO manifest script
│   ├── security/               # SIP firewall allowlist template
│   ├── observability/          # Prometheus alerts & Grafana dashboard definitions
│   └── helm/callpilot/         # Kubernetes Helm chart
├── pipecat/                    # Pipecat framework & local compatibility shims
├── scripts/                    # OpenAPI generator, demo tenant seed (seed_callpilot_demo.py) & dev helpers
├── docs/                       # Architecture specs, design screens, OpenAPI schema, hardening plans & evidence
└── .github/                    # CI workflows, PR template, and issue templates
```

---

## Quick Start (Single-VM Docker Compose)

1. Copy environment template and configure secrets (`0600` permissions):
   ```bash
   cp .env.example api/.env
   ```
2. Build and launch the complete 12-container `--profile telephony` stack:
   ```bash
   docker compose -f deploy/single-vm/docker-compose.prod.yml --env-file api/.env build api
   docker compose -f deploy/single-vm/docker-compose.prod.yml --env-file api/.env --profile telephony up -d --build
   ```
3. Verify health & seed demo tenant data (pass credentials via CLI or `CALLPILOT_DEMO_PASSWORD`):
   ```bash
   curl -sf http://127.0.0.1:8080/api/v1/health
   docker exec -e DATABASE_URL="$(grep '^DATABASE_URL=' api/.env | cut -d= -f2-)" single-vm-api-1 \
     python scripts/seed_callpilot_demo.py
   ```

For TLS certificates, Coturn NAT setup, BD IPTSP SIP firewall rules, and PG17 backup/restore drills, see [`deploy/single-vm/RUNBOOK.md`](deploy/single-vm/RUNBOOK.md).

---

## Security & Compliance Highlights

- **Strict Multi-Tenant Isolation:** Every tenant table requires `organization_id` and enforces PostgreSQL `FORCE ROW LEVEL SECURITY` via non-superuser `callpilot_app`.
- **5-Role RBAC:** `SUPER_ADMIN`, `ORG_ADMIN`, `SUPERVISOR`, `AGENT`, and `ANALYST` enforced server-side on every endpoint and UI action.
- **Bangladesh Telecom & Privacy Guardrails:**
  - Server-side E.164 (`+880`) normalization via `phonenumbers`
  - Mandatory DND + PDPA voice consent verification before any outbound dial (no bypass flag)
  - Configurable `Asia/Dhaka` calling hours with automatic `scheduled_for` campaign deferral
  - Pre-call Bangla/English recording disclosure (`callpilot_disclosure.lua`) and `>= 180`-day CDR retention lock
  - Immutable audit logging for recording downloads, exports, DND updates, role changes, and `.env` mutations

---

## Testing & Verification

```bash
# Frontend (ui/)
npm --prefix ui run lint
./ui/node_modules/.bin/tsc -p ui/tsconfig.json --noEmit
npm --prefix ui run test -- --run
npm --prefix ui run build

# Backend (inside callpilot-api:latest with live PG17 & Redis)
pytest -p no:langsmith api/tests/test_h1_tenant_isolation_pg.py api/tests/test_h2_call_control_esl.py \
  api/tests/test_h3_compliance_dial_guard.py api/tests/test_h4_billing_mps.py \
  api/tests/test_h6_freeswitch_live_pipeline.py api/tests/test_h7_demo_seed.py \
  api/tests/test_h8_security_ops.py api/tests/test_hardening_integration.py
```

---

## Documentation & Licensing

- **Implementation & UI Specs:** [`docs/CALLPILOT_IMPLEMENTATION_PLAN.md`](docs/CALLPILOT_IMPLEMENTATION_PLAN.md), [`docs/CALLPILOT_UI_UX_SPEC.md`](docs/CALLPILOT_UI_UX_SPEC.md)
- **Release Readiness & Evidence Logs:** [`docs/RELEASE_READINESS.md`](docs/RELEASE_READINESS.md), [`docs/PROGRESS.md`](docs/PROGRESS.md), [`docs/evidence/`](docs/evidence/)
- **License & Notices:** [`LICENSE`](LICENSE) (Apache 2.0) · [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)
