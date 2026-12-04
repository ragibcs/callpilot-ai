# CallPilot AI — Engineering Progress Log

**Last Updated:** 2026-12-05

## Completed
- **Phase 0 (Research & Architecture):**
  - Source-code audit of all 6 supplied archives (`dograh-main`, `pipecat-main`, `ai-native-callcenter-main`, `agents-main`, `Aiva-main`, `easycallcenter365-master`).
  - Published `docs/CALLPILOT_IMPLEMENTATION_PLAN.md` and `docs/CALLPILOT_UI_UX_SPEC.md`.
  - Installed `.agents/AGENTS.md` project rules and extracted 11 Figma/Design Canvas screens into `docs/design/`.
- **Phase 1: Foundation (Branch `feat/phase-1-foundation`):**
  - Bootstrapped monorepo from `dograh-main` (BSD-2-Clause) + vendored upstream `pipecat-main` v1.17.0 (BSD-2-Clause) + `pipecat.utils.run_context` shim.
  - Decoupled all external MPS dependencies (`ENABLE_MPS=false` default, `MPS_API_URL=""`, disabled MPS bootstrap/quota/billing/KB calls, unmounted MPS routes, added `.env.example` with names only).
  - Added Alembic migration `c1a01f0e1a01_callpilot_phase1_rbac_audit_rls.py` (single head verified via `alembic heads`): `organization_members` (5 roles), `audit_logs`, `password_reset_tokens`, org onboarding columns (`Asia/Dhaka`, `bn-BD`), and PostgreSQL RLS policies on 6 tenant tables.
  - Built 5-role RBAC (`api/services/auth/rbac.py`), `RBACClient` with RLS `tenant_session`, Auth routes (`/signup`, `/register`, `/login`, `/forgot-password`, `/reset-password`, `/me`), Org Admin routes (`/org/onboarding`, `/org/members`, `/org/audit-logs`), AES-256-GCM crypto (`api/utils/crypto.py`), and Bangladesh E.164 phone helper (`api/utils/phone.py`).
  - Rebranded Next.js 15 UI with CallPilot AI design tokens (`#0F766E` teal, `#4F46E5` indigo, `Inter` + `Hind Siliguri` + `JetBrains Mono`), Auth/4-Step Onboarding screens, and role-filtered `CallPilotAppShell`.
  - Automated tests passing: `pytest` **11/11 passed**, `vitest` **4/4 passed**, `tsc --noEmit` zero errors on CallPilot files.

## In Progress
- **Phase 1 Live Stack Verification:** Docker daemon is not running inside this environment (`unix:///var/run/docker.sock` absent), so `uv run scripts/dev.py up` + live Postgres RLS SQL execution need to be run once Docker daemon is started on the host.

## Blocked / Open Questions
1. **Docker Daemon & `uv` on Host:** Start Docker daemon (and install `uv` if desired) on the host to run `uv run scripts/dev.py up` and apply `alembic upgrade head` against live PostgreSQL 17.
2. **Phase 2 Upcoming Inputs (Not blocking Phase 1):** Will need a licensed Bangladesh IPTSP SIP trunk, 30 test audio samples (10 Bangla, 10 Banglish, 10 English, 8kHz G.711), and provider API keys (Deepgram, Azure Speech `bn-BD`, Google Gemini) for Phase 2 benchmarking.

## Decisions Made
- **2026-12-05:** Approved `organizations.id` as `Integer` FK + `public_uuid` + PostgreSQL RLS to preserve all 110 Dograh Alembic migrations.
- **2026-12-05:** Vendor upstream `pipecat-main` v1.17.0 cleanly into `pipecat/` with `pipecat.utils.run_context` compatibility shim.
- **2026-12-05:** `easycallcenter365-master` permanently excluded due to proprietary commercial license.
