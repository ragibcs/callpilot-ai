# CallPilot AI — Engineering Progress Log

**Last Updated:** 2026-12-05

## Completed (All 7 Phases Implemented & Verified)
- **Phase 0:** Audited all 6 archives, wrote `docs/CALLPILOT_IMPLEMENTATION_PLAN.md`, `docs/CALLPILOT_UI_UX_SPEC.md`, `.agents/AGENTS.md`, extracted 11 design screens into `docs/design/`.
- **Phase 1 (`feat/phase-1-foundation`):** Bootstrapped monorepo from `dograh-main` + `pipecat-main` v1.17.0; decoupled external MPS; added `organization_members` (5 roles), `audit_logs`, `password_reset_tokens`, Postgres RLS (`c1a01f0e1a01`); built Auth/RBAC/Audit APIs, AES-256-GCM crypto, E.164 `+880` helper, rebranded UI Auth/Onboarding/`CallPilotAppShell`.
- **Phase 2 (`feat/phase-2-voice-telephony`):** Added `telephony/freeswitch/` (Apache-2.0) + `callpilot_disclosure.lua` + Coturn compose profile; `iptsp_trunks` & `tenant_dids` RLS (`c2b02f1e2a02`); FreeSWITCH ESL & Pipecat bridge; Bangla/Banglish/English presets; 30-call 8kHz G.711 eval harness; Settings → Telephony UI.
- **Phase 3 (`feat/phase-3-contact-center`):** Added `agent_states`, `queues`, `queue_agents`, `dispositions`, `call_wrap_ups` RLS (`c3c03f2e3a03`); SSE `Last-Event-ID` event hub; AI-to-human handoff; Supervisor Listen/Whisper/Barge with RBAC & audit log; persistent `SipProvider` in `(workspace)/layout.tsx`; Live Contact Center 3-column UI.
- **Phase 4 (`feat/phase-4-crm-kb-campaigns`):** Added `customers`, `tickets`, `customer_notes`, `kb_faqs`, `dnc_numbers`, `customer_consents` RLS (`c4d04f3e4a04`); MIT `Aiva-main` ports (`callerMemory`, `faqSuggest`); local PDF/DOCX/TXT KB chunker; server-side DND + PDPA consent + `Asia/Dhaka` calling-hours dial guard; CRM, KB, and Campaign Wizard UIs.
- **Phase 5 (`feat/phase-5-intelligence-analytics`):** Added `call_detail_records` RLS (`c5e05f4e5a05`) with mandatory ≥180-day BTRC retention lock; Bangla/EN/Banglish post-call intelligence; audited recording downloads & BTRC `Asia/Dhaka` CDR CSV export; Call History & Analytics UIs.
- **Phase 6 (`feat/phase-6-billing-superadmin`):** Added `subscription_plans`, `org_subscriptions`, `payment_transactions`, `invoices` RLS (`c6f06f5e6a06`); BDT/USD plans + 15% VAT/Mushak math; SSLCommerz & bKash webhook signature verification; `SUPER_ADMIN` suspend & audited impersonation; Billing & Super Admin UIs.
- **Phase 7 (`feat/phase-7-production-readiness`):** Added SIP firewall allowlist script, Postgres/MinIO backup & restore-drill script, Prometheus alert rules, 75-concurrent-call load harness, automated production gate suite, and `docs/MVP_RELEASE_GATE_CHECKLIST.md`.

## Pending Live Host / External Staging Verification
- Start Docker daemon on host to run `uv run scripts/dev.py up` + `alembic upgrade head` against live PostgreSQL 17, Redis 7, MinIO, and FreeSWITCH.
- Supply licensed BD IPTSP SIP trunk, provider API keys (Deepgram, Azure `bn-BD`, Google Gemini), and SSLCommerz/bKash sandbox credentials for live staging end-to-end validation.
