# Phase 1 Plan — Foundation (CallPilot AI)

**Phase:** 1 of 7 — Foundation  
**Date:** 2026-12-05  
**Status:** Awaiting User Approval (Pre-Implementation Audit Complete — Zero Feature Code Written)

---

## 1. Pre-Implementation Audit Results (Part B First Action)

### 1.1 Section 18 Repository Path Inventory
All **29/29** source paths referenced in `docs/CALLPILOT_IMPLEMENTATION_PLAN.md` Section 18 were verified against the supplied archives (`dograh-main`, `pipecat-main`, `ai-native-callcenter-main`, `Aiva-main`). `easycallcenter365-master` was **not** touched (forbidden proprietary license).

- **`dograh-main` (9/9 OK):** `api/services/{pipecat,workflow,campaign,call_concurrency,telephony}`, `api/db`, `ui/src`, `api/tasks/knowledge_base_processing.py`, `api/services/mps_billing.py`.
- **`pipecat-main` (7/7 OK):** `src/pipecat/transports/sip`, `src/pipecat/extensions/{voicemail,ivr}`, `src/pipecat/services/{deepgram,azure,google,elevenlabs}`.
- **`ai-native-callcenter-main` (9/9 OK):** `freeswitch/{Dockerfile,conf,scripts}`, `internal/store/migrations/{00002_telephony,00005_call_ledger,00010_after_call_work,00036_do_not_call_numbers}.sql`, `internal/agents/state.go`, `web/src/lib/xlsx.ts`.
- **`Aiva-main` (4/4 OK):** `lib/{callerMemory,insights,faqSuggest,slots}.ts`.
- **UI Design Assets (`CallPilot AI — UI Design-project.zip`):** Extracted to `docs/design/` — contains all **11** interactive HTML design canvas screens (`Login.dc.html`, `Main.dc.html`, `AgentStudio.dc.html`, `ContactCenter.dc.html`, `CRM.dc.html`, `CampaignWizard.dc.html`, `CallHistory.dc.html`, `KnowledgeBase.dc.html`, `Analytics.dc.html`, `Billing.dc.html`, `SuperAdmin.dc.html`) matching the exact tokens in `docs/CALLPILOT_UI_UX_SPEC.md` (`#0F766E` teal, `#4F46E5` indigo, Slate neutrals, `Inter` + `Hind Siliguri` + `JetBrains Mono`).

### 1.2 Audit: `dograh-main/pipecat` vs. Upstream `pipecat-main` v1.17.0
- **Submodule Finding:** In `dograh-main.zip`, `dograh-main/pipecat/` is an empty git submodule mount point (`.gitmodules` points to `https://github.com/dograh-hq/pipecat.git`).
- **Import Compatibility Audit:** Static analysis of all `pipecat.*` imports across `dograh-main/api/` (excluding tests) found **140 unique module imports**:
  - **120 / 140** exist natively in upstream `pipecat-main` v1.17.0.
  - **20 / 140** are Dograh-fork-specific modules:
    - *4 MPS/Dograh-hosted services (REMOVE with MPS):* `pipecat.services.dograh.{flux.stt,llm,stt,tts}`
    - *4 carrier serializers (REMOVE unused / keep Asterisk compat if needed):* `pipecat.serializers.{asterisk,call_strategies,cloudonix,vobiz}`
    - *6 niche providers (REMOVE/optional):* `pipecat.services.huggingface.{llm,stt}`, `pipecat.services.minimax.llm`, `pipecat.services.speaches.{llm,stt,tts}`
    - *6 small utility/processor shims (PORT cleanly into `api/services/pipecat/compat/`):* `pipecat.audio.mixers.silence_mixer`, `pipecat.processors.filters.spoken_text_processor`, `pipecat.utils.enums`, `pipecat.utils.run_context`, `pipecat.utils.text.transforms.spoken_text`, `pipecat.utils.tracing.langfuse_helpers`.
- **Decision:** Vendor upstream `pipecat-main` v1.17.0 directly into `pipecat/` and replace the 6 small fork shims locally under `api/services/pipecat/compat/`, giving CallPilot AI a clean, un-forked BSD-2-Clause Pipecat v1.17.0 runtime with zero dependency on `dograh-hq/pipecat.git`.

### 1.3 Complete Audit of External MPS Dependencies in `dograh-main`
Verified **30 backend files** and **4 frontend files** referencing Dograh's external Model Proxy Service (`MPS_API_URL`, `DOGRAH_MPS_SECRET_KEY`, `mps_service_key_client`):

| Bucket | Exact Files | Phase 1 Action |
|---|---|---|
| **1. Core MPS Client & Constants** | `api/constants.py`, `api/services/mps_service_key_client.py`, `api/services/managed_model_services.py` | Disable MPS by default (`ENABLE_MPS=false`); make `mps_service_key_client` a no-op stub that never makes outbound HTTP calls. |
| **2. Boot / Signup / Service Keys** | `api/app.py`, `api/services/organization_bootstrap.py`, `api/services/dograh_account_connect.py`, `api/routes/dograh_account_connect.py`, `api/routes/service_keys.py`, `api/services/auth/depends.py`, `api/routes/user.py` | Unmount `dograh_account_connect` and `service_keys` routes; remove MPS key provisioning from `organization_bootstrap.py` so org creation is 100% local. |
| **3. Quota & Billing** | `api/services/quota_service.py`, `api/services/mps_billing.py`, `api/services/workflow_run_billing.py`, `api/routes/organization_usage.py` | Replace MPS HTTP quota check in `quota_service.py` with local PostgreSQL `OrganizationUsageCycleModel` check; decouple `workflow_run_billing.py` from MPS (full BDT billing in Phase 6). |
| **4. Model Proxy & Cloudonix** | `api/services/configuration/{ai_model_configuration,check_validity}.py`, `api/services/gen_ai/embedding/factory.py`, `api/services/pipecat/{agent_runtime_factory,run_pipeline,service_factory}.py`, `api/services/workflow/{builder_runtime/errors,builder_runtime/model,text_chat_runner,transfer_introduction}.py`, `api/routes/{workflow,workflow_recording}.py`, `api/services/telephony/providers/cloudonix/{config,provisioning,setup}.py` | Default all LLM/STT/TTS/Embedding providers to direct tenant/env API keys (OpenAI, Google, Deepgram, Azure, Anthropic) instead of `MPS_API_URL`; disable Cloudonix MPS auto-provisioning. |
| **5. KB Parsing & UI** | `api/tasks/knowledge_base_processing.py`, `ui/src/app/workflow/[workflowId]/run/[runId]/components/ApiKeyErrorDialog.tsx`, `.../hooks/useWebSocketRTC.tsx`, `ui/src/client/{sdk,types}.gen.ts` | Stub `knowledge_base_processing.py` to fail gracefully with a local-parser placeholder until Phase 4 (`pymupdf`/`python-docx`); regenerate `ui/src/client/` via `@hey-api/openapi-ts`. |

---

## 2. Proposed Monorepo Layout

```text
callpilot-ai/ (or workspace root /home/ragib/Downloads/call-center/)
├── .agents/AGENTS.md              # Persistent project rules (already created)
├── api/                           # FastAPI + SQLAlchemy 2 + Alembic + ARQ + Pipecat runtime (from dograh-main/api)
├── ui/                            # Next.js 15 + React 19 + Tailwind v4 + Radix UI (from dograh-main/ui)
├── pipecat/                       # Clean upstream pipecat-main v1.17.0 (BSD 2-Clause)
├── telephony/
│   └── freeswitch/                # Placeholder in Phase 1; populated in Phase 2 from ai-native-callcenter-main/freeswitch
├── deploy/                        # Docker Compose, Helm, Prometheus/Grafana (from dograh-main/deploy)
├── scripts/                       # Unified dev runner scripts/dev.py (adapted from dograh-main/scripts)
├── config/coturn/                 # Coturn config (from dograh-main/config/coturn)
├── docs/
│   ├── CALLPILOT_IMPLEMENTATION_PLAN.md
│   ├── CALLPILOT_UI_UX_SPEC.md
│   ├── PROGRESS.md
│   ├── design/                    # 11 exported HTML design canvas screens
│   └── phases/                    # phase-1-plan.md ... phase-7-plan.md
├── docker-compose-local.yaml      # Postgres 17+pgvector, Redis 7, MinIO
└── .env.example                   # Env var NAMES only (zero secrets)
```

---

## 3. Open Design Decision (Conflict Check — Requires Your OK)

> **Conflict Found:** `.agents/AGENTS.md` Rule 1 specifies `organization_id UUID NOT NULL`, whereas `dograh-main/api/db/models.py` already defines `organizations.id` as **`Integer`** across 20+ existing tables and Alembic migrations (`users.selected_organization_id`, `workflows.organization_id`, `campaigns.organization_id`, `knowledge_base_documents.organization_id`, etc.).
>
> **Proposed Default:** Keep `organizations.id` as **`Integer`** (preserving all existing Dograh tables, migrations, and 392 backend tests) and enforce `organization_id INTEGER NOT NULL REFERENCES organizations(id)` + PostgreSQL RLS (`current_setting('app.current_org_id', true)::int`) on all new CallPilot tables, while adding `public_uuid UUID UNIQUE DEFAULT gen_random_uuid()` on `organizations` for external API references.
>
> *Please confirm if you approve this default (or prefer rewriting all Dograh PKs to UUID).*

---

## 4. Phase 1 Implementation Scope

### 4.1 Tasks
1. **Bootstrap Monorepo:** Initialize git repo (`main` + feature branch `feat/phase-1-foundation`), unpack `dograh-main` into workspace root (`api/`, `ui/`, `deploy/`, `scripts/`, `config/`, `docker-compose-local.yaml`), vendor `pipecat-main` v1.17.0 into `pipecat/`, and add `api/services/pipecat/compat/` shims.
2. **Remove MPS Hard Dependencies:** Decouple all 30 backend MPS touchpoints so `api` and `arq` boot and create orgs with **zero** outbound HTTP calls to `services.dograh.com`.
3. **Database Migrations (Alembic):**
   - Add `organization_members` (`id`, `organization_id NOT NULL`, `user_id NOT NULL`, `role` enum: `SUPER_ADMIN | ORG_ADMIN | SUPERVISOR | AGENT | ANALYST`, `skills JSONB`, `sip_extension`, `is_active`, `created_at`, unique `(organization_id, user_id)`).
   - Add `audit_logs` (`id`, `organization_id NOT NULL`, `actor_user_id`, `actor_role`, `action`, `resource_type`, `resource_id`, `metadata_json JSONB`, `ip_address`, `created_at`).
   - Add `password_reset_tokens` (`id`, `user_id`, `token_hash`, `expires_at`, `used_at`) and org onboarding metadata (`industry`, `timezone` default `'Asia/Dhaka'`, `default_language`, `onboarding_completed_at`) on `organizations`.
   - Enable **PostgreSQL Row-Level Security (RLS)** policies on `organization_members`, `audit_logs`, `workflows`, `campaigns`, `knowledge_base_documents`, and `api_keys` using `app.current_org_id` + `app.is_superadmin` session variables set per request in FastAPI DB dependency.
4. **Backend Auth, 5-Role RBAC & Audit Logging:**
   - Extend `api/routes/auth.py` with `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `POST /api/v1/auth/forgot-password`, `POST /api/v1/auth/reset-password`, `GET /api/v1/auth/me` (returns active org + role + permissions).
   - Add `api/services/auth/rbac.py` (`require_roles(...)` dependency enforced on every route) and `api/services/audit/logger.py` (`record_audit_event(...)`).
   - Add `GET/POST/PATCH /api/v1/org/members`, `PATCH /api/v1/org/onboarding`, and `GET /api/v1/org/audit-logs`.
   - Regenerate `ui/src/client/` using `@hey-api/openapi-ts`.
5. **Frontend Rebrand, Auth, 4-Step Onboarding & AppShell (per `docs/CALLPILOT_UI_UX_SPEC.md` & `docs/design/`):**
   - Apply CallPilot AI design tokens (`#0F766E` teal, `#4F46E5` indigo, Slate palette, `Inter` + `Hind Siliguri` + `JetBrains Mono` via `next/font/google`, Bangla `line-height: 1.6`).
   - Implement `(auth)` routes: `/login`, `/register`, `/forgot-password`, and 4-step `/onboarding` (Org Profile → Language & AI Preset → Telephony Setup / Skip → Invite Team) matching `docs/design/Login.dc.html`.
   - Implement `(workspace)/layout.tsx` AppShell matching `docs/design/Main.dc.html`: 240px collapsible Sidebar with role-filtered nav groups (`Operations`, `AI & Automation`, `Customers`, `Administration`, `Platform`), 56px TopHeader (breadcrumb, `Ctrl+K` search, presence/WSS placeholders, `EN | বাংলা` toggle, profile menu), and clean placeholder shells for Phase 2–6 routes.

### 4.2 New Dependencies
- **Backend:** `phonenumbers` (E.164 `+880` validation), `cryptography` (AES-256-GCM credential encryption helper — verify if already in `api/requirements.txt`).
- **Frontend:** None beyond `dograh-main/ui/package.json` (`lucide-react`, `@radix-ui/*`, `zustand`, `@hey-api/openapi-ts` already present).

### 4.3 Tests & Exact Phase 1 Gate Checks
1. **Stack Boot:** `uv run scripts/dev.py setup && uv run scripts/dev.py up` boots Postgres 17+pgvector, Redis 7, MinIO, FastAPI, ARQ, and Next.js cleanly with **zero MPS HTTP calls** (verified via network-mocked test + startup logs).
2. **Tenant Isolation (`pytest`):** `api/tests/test_tenant_isolation.py` proves Org A cannot read/mutate Org B's members, workflows, API keys, or audit logs (both at API layer and via PostgreSQL RLS).
3. **RBAC Matrix (`pytest`):** `api/tests/test_rbac_matrix.py` tests all 5 roles (`SUPER_ADMIN`, `ORG_ADMIN`, `SUPERVISOR`, `AGENT`, `ANALYST`) against protected endpoints (verifying `200`/`403` strictly).
4. **Audit Logs (`pytest`):** `api/tests/test_audit_logs.py` verifies role changes and sensitive actions write immutable rows to `audit_logs`.
5. **Frontend (`vitest`):** `ui/src/components/layout/__tests__/AppShell.test.tsx` verifies role-filtered sidebar items and auth/onboarding forms render with loading/empty/error states.

---

**Stopping here per workflow rules.** Reply to approve this plan (and confirm the `organizations.id` Integer + RLS default above), and I will immediately execute Phase 1 on branch `feat/phase-1-foundation`.
