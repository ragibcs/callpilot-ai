# CallPilot AI — Technical Research, Architecture & Implementation Plan (Phase 1)

**Document Version:** 1.0  
**Research Date:** 2026-12-05  
**Scope:** Phase 1 — Repository Intelligence, Independent Technical Research, Unified Architecture, Bangladesh Market Readiness, and Phased Implementation Roadmap  
**Status:** Planning Deliverable (No source code modified or implemented)

---

## 1. Executive Summary

**CallPilot AI** is a multi-tenant, AI-powered voice calling and hybrid contact center SaaS platform engineered primarily for the **Bangladesh market** (banks, MFS providers like bKash/Nagad, telcos, e-commerce, hospitals/clinics, and SMEs) with native support for **Bangla**, **English**, and **Banglish (Bangla–English code-switching)** and an architecture ready for future international expansion.

Following a source-code-verified audit of all six supplied open-source archives (`agents-main.zip`, `ai-native-callcenter-main.zip`, `Aiva-main.zip`, `dograh-main.zip`, `easycallcenter365-master.zip`, and `pipecat-main.zip`) and independent technical research on telephony, Bangla voice AI, and Bangladesh regulatory requirements, our core architectural recommendation is:

1. **Primary Foundation — `dograh-main` (Dograh v1.53.0, BSD 2-Clause):** Adopt Dograh as the core SaaS application foundation. It is the **only** supplied repository that is already a production-grade, multi-tenant AI voice SaaS platform built on a unified modern stack (**FastAPI + Python 3.13 + PostgreSQL 17/`pgvector` + Redis 7/ARQ + MinIO/S3 + Next.js 15/React 19 + Pipecat**), with 484 automated tests, visual workflow orchestration, 15+ STT / 18+ TTS / 14+ LLM / 7 Realtime S2S providers, 9 telephony adapters, outbound CSV campaigns with circuit breakers, `pgvector` Knowledge Base, post-call QA & disposition extraction, API keys, usage tracking, and Super Admin tooling.
2. **Core Voice Runtime — `pipecat-main` (Pipecat v1.17.0, BSD 2-Clause):** Dograh already embeds a Pipecat submodule. Leverage upstream Pipecat v1.17.0 capabilities (`SIPTransport` via `baresip-python`, `IVRNavigator`, `VoicemailDetector`, `AudioBufferProcessor`, `LLMClassifier`, OpenTelemetry tracing, and 45 STT / 67 TTS / 16 Realtime S2S integrations including Bangla-capable providers).
3. **Telephony Switch & Contact Center Modules — `ai-native-callcenter-main` (v0.9.4, Apache 2.0):** Do **not** merge its Go backend into Dograh's Python/Next.js codebase. Instead:
   - **Reuse/Adapt** its self-hosted **FreeSWITCH** Docker image, Sofia SIP profiles, Lua dialplan scripts, and `mod_callcenter` configuration (`freeswitch/`) as CallPilot AI's independent **Telephony Switch & Bangladesh IPTSP SIP Edge**.
   - **Adapt** its proven relational schemas and contact-center patterns (human agent states, queue routing, supervisor Listen/Whisper/Barge, ACW wrap-ups, `dnc_numbers`, `audit_logs`, and Excel `.xlsx` campaign upload) into Dograh's multi-tenant FastAPI + PostgreSQL + Next.js stack.
4. **Selective Utility Patterns — `Aiva-main` (v0.3.0, MIT):** Do **not** use as a foundation (flat JSON DB, non-streaming TwiML prototype). Adapt its clean MIT patterns for returning-caller memory (`lib/callerMemory.ts`), FAQ-gap mining (`lib/faqSuggest.ts`), structured post-call insights (`lib/insights.ts`), and clinic/SME appointment slot logic (`lib/slots.ts`).
5. **Selective Reference Only — `agents-main` (LiveKit Agents v1.9.1, Apache 2.0 + proprietary `MODEL_LICENSE`):** Defer LiveKit Agents for MVP to avoid dual voice-framework complexity and LiveKit `MODEL_LICENSE` restrictions on proprietary EOT weights; reference its warm-transfer and AMD patterns as needed.
6. **Reject Completely — `easycallcenter365-master` (v0.0.1-SNAPSHOT, Proprietary Commercial License):** **Do not reuse any code.** Its `LICENSE` explicitly forbids free commercial use without paid authorization, its stack is EOL (Java 8, Spring Boot 2.3.3, `fastjson 1.1.43` with critical RCE CVEs), it has zero tests, and its GUI and FreeSWITCH ASR/TTS binary modules are missing.
7. **Independent Development Required:** Local self-hosted Knowledge Base document parsing (replacing Dograh's external MPS dependency), Human Agent Contact Center UI + WebRTC browser softphone (`SIP.js` over FreeSWITCH WSS), native multi-tenant CRM & ticketing, in-app granular RBAC & audit logging, native DND & PDPA 2026 Consent Ledger, and local Bangladesh SaaS billing (**SSLCommerz** & **bKash Tokenized Checkout**).

---

## 2. Repository Inventory

All six archives in `/home/ragib/Downloads/call-center/` were extracted/inspected directly from source code on **2026-12-05**:

| Archive Filename | Actual Repository / Package | Verified Version | Verified License (`LICENSE` / Manifest) | Primary Language & Stack | Commercial Reuse Verdict |
|---|---|---|---|---|---|
| `dograh-main.zip` | `dograh-hq/dograh` (`dograh-api` + `ui`) | `1.53.0` | **BSD 2-Clause** (Zansat Technologies) | Python 3.13 (FastAPI, SQLAlchemy 2, ARQ), Next.js 15 / React 19, PG17+pgvector, Redis 7, MinIO, Pipecat | **PRIMARY FOUNDATION** |
| `pipecat-main.zip` | `pipecat-ai/pipecat` (`pipecat-ai`) | `1.17.0` (`CHANGELOG.md`) | **BSD 2-Clause** (Daily) | Python ≥3.11 (asyncio, FastAPI, ONNX, `baresip-python`, OpenTelemetry) | **REUSE (Core Voice Engine)** |
| `ai-native-callcenter-main.zip` | `rasonyang/ai-native-callcenter` (`aicc`) | `v0.9.4` (`2026-12-03`) | **Apache 2.0** | Go 1.27.4 (`chi/v5`, `pgx/v5`, `sqlc`, Goose), React 19/Vite 8, **FreeSWITCH** + Lua, SeaweedFS | **ADAPT (FreeSWITCH Edge + CC Schemas/Patterns)** |
| `agents-main.zip` | `livekit/agents` (`livekit-agents`) | `1.9.1` | **Apache 2.0** (code) + **LiveKit Model License** (proprietary EOT weights) | Python ≥3.10 (`livekit`, `aiohttp`, 92 plugins, OTel/Prometheus) | **DEFER / REFERENCE ONLY** |
| `Aiva-main.zip` | `7XLabs/aiva` (`aiva`) | `0.3.0` | **MIT** | TypeScript, Next.js 14, Tailwind v3, flat JSON file DB, Twilio TwiML, Anthropic SDK | **SELECTIVE PATTERN ADAPTATION** |
| `easycallcenter365-master.zip` | `com.tydic.fs:easycallcenter365` | `0.0.1-SNAPSHOT` | **PROPRIETARY** (*"Not free software. Commercial use requires payment for authorization."*) | Java 8, Spring Boot 2.3.3 (EOL), MyBatis/JDBC, MySQL, Netty 4.1.33, `fastjson 1.1.43` | **REJECT (License + Security Blockers)** |

---

## 3. Individual Repository Analysis

### 3.1 `dograh-main` (`dograh-hq/dograh` v1.53.0)
- **Structure:** `api/` (FastAPI backend, Pipecat voice pipelines, telephony providers, ARQ workers, Alembic migrations, FastMCP server, 392 test files), `ui/` (Next.js 15 App Router, React 19, Tailwind v4, Radix/shadcn, `@xyflow/react` visual editor, Recharts, Zustand, 92 Vitest files), `pipecat/` (git submodule), `sdk/` (Python & TS SDKs), `deploy/` (Helm chart + Prometheus/Grafana configs), `scripts/dev.py`, `evals/`.
- **Database & Storage:** PostgreSQL 17 with `pgvector` (`SQLAlchemy 2.0.43` async + `asyncpg` + `Alembic 1.16.5`); Redis 7 (`ARQ 0.26.3` + concurrency locks + TTS cache + circuit breakers); MinIO / AWS S3 (`aioboto3`) for recordings and uploaded documents.
- **Auth & Multi-Tenancy:** Dual-mode (`AUTH_PROVIDER=local` bcrypt + JWT, or hosted Stack Auth); full `OrganizationModel` multi-tenancy across DB queries; `APIKeyModel` (`X-API-Key`); `is_superuser` Super Admin routes (`api/routes/superuser.py`).
- **Voice & AI Engine:** Built on Pipecat (`api/services/pipecat/`). Supports **15+ STT** (Deepgram, Azure Speech, Google, Sarvam, ElevenLabs, Speechmatics, Gladia, Soniox, OpenAI, AssemblyAI, Cartesia, etc.), **18+ TTS** (Azure Speech, Google, ElevenLabs, Deepgram, Cartesia, OpenAI, Sarvam, Murf, MiniMax, etc.), **14+ chat LLMs**, and **7 native Realtime S2S models** (OpenAI Realtime, Azure Realtime, Gemini Live, Gemini Live Vertex, AWS Nova Sonic, Grok Realtime, Ultravox). Includes Silero VAD, `LocalSmartTurnAnalyzerV3`, bundled RNNoise (`api/native/rnnoise/`), bounded-race LLM fallback (`fallback_llm.py`), Redis TTS audio caching (`tts_cache/`), prompt caching, and AMD (`AnswerSupervisor`).
- **Telephony:** 9 providers (`api/services/telephony/providers/`): Twilio, Vonage, Plivo, Telnyx, Cloudonix, Exotel, Vobiz, **Asterisk ARI** (`ari_manager.py` + VICIdial writeback), and **WhatsApp**; plus WebRTC (`SmallWebRTCTransport` + Coturn TURN credentials).
- **Campaigns, KB & Intelligence:** CSV outbound campaigns with `CampaignOrchestrator`, retry scheduler, Redis circuit breaker, and per-org concurrency limits; `pgvector` KB (`KnowledgeBaseDocumentModel`, `KnowledgeBaseChunkModel`) — **caveat:** document parsing delegates to Dograh's external MPS (`api/tasks/knowledge_base_processing.py`); call recording + transcript storage; post-call disposition extraction & LLM QA analysis; daily reports.
- **Gaps:** No human agent contact center (no agent desktop/ACD/supervisor listen-whisper-barge), no native CRM/tickets, no internal DNC/consent DB, no granular in-app RBAC or `audit_logs`, external MPS dependency for KB parsing and billing.
- **Maturity:** **High (Production-Ready AI Voice SaaS foundation)**.

### 3.2 `pipecat-main` (`pipecat-ai/pipecat` v1.17.0)
- **Structure:** `src/pipecat/` (1,187 files: `adapters/`, `audio/`, `bus/`, `classifiers/`, `extensions/`, `flows/`, `frames/`, `observers/`, `pipeline/`, `processors/`, `runner/`, `serializers/`, `services/`, `transports/`, `turns/`, `workers/`), `tests/` (490 test modules), `examples/` (619 files), `evals/`.
- **Capabilities:** Pure Python ≥3.11 real-time voice/multimodal pipeline framework (`BSD-2-Clause`). **45 STT**, **67 TTS**, **58 LLM**, **16 Realtime S2S** classes; Silero/Krisp/AIC VAD; Smart Turn V3 ONNX; eager/speculative turn detection; `FlowManager` state machines; native MCP client; `AudioBufferProcessor`; `IVRNavigator` & `VoicemailDetector`; native **`SIPTransport`** (`baresip-python` supporting registration & registration-less SIP trunks, DTMF, hold/resume, blind REFER & attended transfer); 7 WebSocket telephony serializers; `RedisBus` / `PGMQBus` multi-worker bus; OpenTelemetry & Sentry.
- **Gaps:** Framework only — zero DB/ORM, zero web UI, zero human contact center, zero CRM, zero campaigns, zero KB/RAG, zero multi-tenancy/billing.
- **Maturity:** **High (Production/Stable library)**.

### 3.3 `ai-native-callcenter-main` (`rasonyang/ai-native-callcenter` v0.9.4)
- **Structure:** `cmd/aicc/` (single Go binary with embedded React SPA), `internal/` (45 Go packages: `aicall/`, `agents/`, `auth/`, `campaign/`, `dialer/`, `esl/`, `flow/`, `httpapi/`, `leadjudge/`, `outbound/`, `postcall/`, `provider/`, `recording/`, `sipsession/`, `store/`, `streamin/`, `telephony/`, `transcribe/`, `voice/`, `webhook/`, `wrapupdraft/`), `freeswitch/` (custom FreeSWITCH Docker image, Sofia SIP profiles, dialplan, Lua scripts, Lua tests), `web/` (React 19 + Vite 8 + TanStack Router/Query + Tailwind v4 + Radix + `read-excel-file`), `deploy/`.
- **Capabilities:** Battle-tested **FreeSWITCH** (`mod_callcenter`, `mod_audio_stream`, ESL, Sofia SIP trunks, DID routing); full **Human Agent Contact Center** (Agent Desktop, `READY`/`NOT_READY`/`LOGGED_OUT` states with granular reasons, 6 ACD queue strategies, Answer/Hold/Mute/DTMF/Blind Transfer, ACW wrap-ups, Supervisor floor with **Listen/Whisper/Barge**, manual QA `quality_reviews`); native Go SIP/RTP speech-to-speech engine (OpenAI, Qwen, Grok, Doubao, Gemini Live); AI-to-human handover; CSV & **Excel (`.xlsx`)** outbound campaigns with DB-backed crash-safe dialer, frequency caps, calling hours, **`dnc_numbers`** DNC registry, and post-call AI Lead Judge; live & post-call transcription + AI wrap-up drafter; **`audit_logs`**, scoped `api_keys`, webhooks, 3-role RBAC (`ADMIN`/`SUPERVISOR`/`AGENT`).
- **Gaps:** **Single-tenant only** (zero `tenant_id`/organizations across 36 tables); no subscriptions/billing; no built-in KB/RAG (externalized to `aicc-knowledge`); no cascaded Bangla STT→LLM→TTS pipeline (only native S2S + gateway); minimal CRM (flat `contacts` table, no tickets); browser softphone relies on a separate Chrome extension (`phone-bridge.ts`) rather than embedded SIP.js; no warm transfer; no sentiment scoring.
- **Maturity:** **High (Production-Ready Single-Tenant Hybrid Call Center)**.

### 3.4 `agents-main` (`livekit/agents` v1.9.1)
- **Structure:** `livekit-agents/` (core framework), `livekit-plugins/` (92 packages), `examples/` (21 suites), `tests/` (296 files).
- **Capabilities:** Production-grade Python WebRTC voice agent runtime (`AgentServer`, multiprocess `ipc/proc_pool.py`, graceful drain). 37 STT, 45 TTS, 12 LLM, 12 Realtime S2S plugins; semantic EOT turn detector; Krisp noise cancellation; `voice/amd/` (FSM+LLM AMD); `voice/ivr/`; `beta/workflows/warm_transfer.py` (SIP warm transfer with supervisor briefing); structured PII capture workflows; `recorder_io/`; granular `UsageCollector`; LLM-as-judge `evals/`; OTel/Prometheus with PII redaction.
- **Gaps:** Framework only — requires external LiveKit Server + LiveKit SIP Server; zero DB, UI, human contact center, CRM, campaigns, KB/RAG, or SaaS multi-tenancy. Proprietary `MODEL_LICENSE` restricts LiveKit EOT weights to LiveKit Agents only.
- **Maturity:** **High (Production-Ready Voice AI SDK)**.

### 3.5 `Aiva-main` (`7XLabs/aiva` v0.3.0)
- **Structure:** `app/` (Next.js 14 App Router + 20 API routes), `components/` (12 components), `lib/` (Anthropic agent, TwiML, flat JSON DB `lib/db.ts`, scheduling, insights, webhooks), `tests/` (16 unit tests).
- **Capabilities:** Clean MIT-licensed SMB AI receptionist prototype using Twilio TwiML `<Gather input="speech">` / `<Say>` (non-streaming turn-based HTTP) + Anthropic Claude with 12 scheduling/order tools, returning-caller memory (`lib/callerMemory.ts`), post-call structured insights (`lib/insights.ts`), cross-call digest (`lib/digest.ts`), and FAQ-gap mining (`lib/faqSuggest.ts`).
- **Gaps:** Prototype-only — flat JSON file DB (`data/store.json`), auth bypass gaps on `/api/broadcast` & `/api/reminders/run`, no real-time audio streaming, no SIP, no outbound voice, no recording, no human contact center, no CRM/tickets, no RAG, no multi-tenant SaaS, React 19/18 dependency mismatch.
- **Maturity:** **Low (Demo / Prototype only)**.

### 3.6 `easycallcenter365-master` (`com.tydic.fs:easycallcenter365` v0.0.1-SNAPSHOT)
- **Structure:** `src/main/java/com/telerobot/fs/` (Spring Boot 2.3.3 + Netty 4.1.33 FreeSWITCH ESL CTI/ACD/Outbound/Robot backend), `sql-scripts/easycallcenter365.sql`, `thirdparty/freeswitch-esl-1.3.jar`, `docs/phone-bar.html`.
- **Capabilities:** FreeSWITCH ESL ACD skill routing, predictive outbound dialer (`BatchTaskManager.java`), SIP gateway load balancing, IVR engine, conferencing, and ESL-driven AI robot streaming.
- **Critical Blockers:**
  1. **Proprietary License:** `LICENSE` explicitly forbids free commercial use.
  2. **Severe Security & Technical Debt:** Java 8, EOL Spring Boot `2.3.3.RELEASE`, `fastjson 1.1.43` (known remote code execution CVEs), unauthenticated `/shutdown` and `/reloadParams` endpoints, zero automated tests (`-Dmaven.test.skip=true`).
  3. **Incomplete Codebase:** Admin UI (`easycallcenter365-gui.jar`) and custom FreeSWITCH ASR/TTS binary modules are missing from the archive.
  4. **Missing SaaS/Modern AI Features:** No WebRTC, no native LLM tool calling (uses regex prompt hacks), no vector RAG, no CRM/tickets, no multi-tenancy/billing, no outbound DNC.
- **Maturity:** **Low / Unusable for CallPilot AI (Rejected)**.

---

## 4. Existing Functionality Inventory

Verified availability across the six repositories (`✅` Implemented in source, `⚠️` Partial/Externalized, `❌` Absent):

| Domain / Capability | `dograh-main` | `pipecat-main` | `ai-native-callcenter` | `agents-main` | `Aiva-main` | `easycallcenter365` |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| **A. AI Voice Engine** | | | | | | |
| Real-time streaming STT→LLM→TTS | ✅ | ✅ | ⚠️ (Gateway) | ✅ | ❌ (TwiML) | ⚠️ (FS ext mod) |
| Native Speech-to-Speech (Gemini Live / OpenAI RT) | ✅ (7) | ✅ (16) | ✅ (5) | ✅ (12) | ❌ | ❌ |
| VAD + Barge-in / Interruptions | ✅ (Silero+SmartTurn) | ✅ (Silero/Krisp/SmartTurn) | ✅ (Backchannel) | ✅ (Silero+EOT) | ⚠️ (Twilio) | ✅ (FS ESL) |
| Structured Tool / Function Calling + MCP | ✅ (+MCP) | ✅ (+MCP) | ✅ (HTTP tools) | ✅ (+MCP) | ✅ (12 tools) | ❌ (Regex hack) |
| Returning-Caller Memory | ⚠️ (Pre-call HTTP) | ⚠️ (Mem0) | ⚠️ (Contact book) | ❌ | ✅ (`callerMemory`) | ❌ |
| **B. Telephony Infrastructure** | | | | | | |
| Self-hosted SIP Switch / Registrar / IPTSP Trunk | ⚠️ (Asterisk ARI) | ⚠️ (`SIPTransport` 1-call) | ✅ (**FreeSWITCH**) | ❌ (Needs LK SIP) | ❌ (Twilio only) | ✅ (FreeSWITCH) |
| Cloud Telephony Providers (Twilio/Telnyx/etc.) | ✅ (9 providers) | ✅ (7 serializers) | ❌ (SIP trunk) | ⚠️ (Twilio conn) | ⚠️ (Twilio in) | ❌ (SIP trunk) |
| Inbound & Outbound Calling | ✅ | ✅ | ✅ | ✅ | ⚠️ (In only) | ✅ |
| WebRTC Browser Audio / Softphone | ✅ (`aiortc`+Coturn) | ✅ (`SmallWebRTC`) | ⚠️ (Chrome ext) | ✅ (LiveKit RTC) | ❌ | ❌ |
| Call Transfer (Cold / Warm) | ✅ (Both) | ✅ (REFER/Attended) | ⚠️ (Blind only) | ✅ (Warm) | ⚠️ (Cold TwiML) | ✅ (Both) |
| DTMF & IVR / AMD | ⚠️ (AMD ✅, DTMF ⚠️) | ✅ (Full) | ✅ (DTMF ✅) | ✅ (Full) | ❌ | ✅ (Full) |
| **C. Human Agent Contact Center** | | | | | | |
| Agent Desktop, States & ACW Wrap-Up | ❌ | ❌ | ✅ | ❌ | ❌ | ⚠️ (GUI missing) |
| ACD Queues & Skill/Tier Routing | ❌ | ❌ | ✅ (`mod_callcenter`) | ❌ | ❌ | ✅ (ESL ACD) |
| Hold / Mute / Transfer Softphone Controls | ❌ | ❌ | ✅ | ❌ | ❌ | ⚠️ (Hold/Xfer) |
| Supervisor Monitor (Listen / Whisper / Barge) | ❌ | ❌ | ✅ (All 3) | ❌ | ❌ | ⚠️ (Listen only) |
| **D. CRM** | | | | | | |
| Customer Profiles, History & Notes | ❌ | ❌ | ⚠️ (Flat contacts) | ❌ | ⚠️ (Implicit) | ❌ (Unused SQL) |
| Ticket Management & Segmentation | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| Screen-Pop | ❌ | ❌ | ✅ (Active call) | ❌ | ❌ | ⚠️ (WS event) |
| **E. Campaign Management** | | | | | | |
| CSV / Excel Bulk Import | ⚠️ (CSV only) | ❌ | ✅ (CSV + `.xlsx`) | ❌ | ❌ | ❌ (GUI missing) |
| Outbound Dialer, Retries & Circuit Breaker | ✅ (Batch+CB) | ❌ | ✅ (AI Paced+CB) | ❌ | ❌ | ✅ (Predictive) |
| DNC / DND Registry | ❌ (VICIdial only) | ❌ | ✅ (`dnc_numbers`) | ❌ | ❌ | ⚠️ (Inbound black) |
| Consent Management Ledger | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| **F. Call Intelligence** | | | | | | |
| Recording Storage (S3/MinIO) & Playback | ✅ | ⚠️ (Capture only) | ✅ (FS/SeaweedFS) | ⚠️ (Local/Cloud) | ❌ | ✅ (Local FS) |
| Live & Post-Call Transcription | ✅ | ✅ (Live) | ✅ (Both) | ✅ (Live) | ⚠️ (Twilio) | ✅ (Live) |
| AI Summaries, Outcomes & Sentiment/QA | ✅ (QA+Dispo) | ⚠️ (`LLMClassifier`) | ⚠️ (Draft+Judge, no sent.) | ⚠️ (Eval judges) | ✅ (`insights.ts`) | ❌ |
| **G. Knowledge Base & RAG** | | | | | | |
| PDF/DOCX Upload & Local Parsing | ⚠️ (External MPS) | ❌ | ❌ (External repo) | ❌ | ❌ | ❌ |
| Vector DB (`pgvector`), Embeddings & RAG Tool | ✅ (`pgvector`) | ❌ | ❌ | ❌ | ❌ | ❌ |
| Structured FAQ Management & Gap Mining | ❌ | ❌ | ❌ | ❌ | ✅ (`faqSuggest`) | ⚠️ (MySQL text) |
| **H. SaaS Infrastructure** | | | | | | |
| Multi-Tenancy (`organization_id`) | ✅ | ❌ | ❌ | ❌ | ⚠️ (JSON key) | ❌ |
| Granular In-App RBAC | ❌ (Superuser only) | ❌ | ✅ (3 roles+scopes) | ❌ | ❌ | ❌ (External GUI) |
| Subscriptions, Usage Metering & Billing | ⚠️ (Usage ✅, MPS bill) | ❌ | ❌ | ⚠️ (Token meter) | ❌ | ❌ |
| Audit Logs & API Keys & Super Admin | ⚠️ (Keys+Admin, no audit) | ❌ | ⚠️ (Audit+Keys, no SA) | ❌ | ❌ | ❌ |

---

## 5. Feature-to-Repository Mapping

| CallPilot AI Feature | Exists? | Best Source Repo | Exact Source Directory / Files | Reuse Strategy | Required Modifications / Notes |
|---|---|---|---|---|---|
| **Multi-Tenant Core App, DB, API & Next.js UI** | Yes | `dograh-main` | `api/app.py`, `api/db/models.py`, `api/routes/organization.py`, `ui/src/` | **REUSE** | Keep as primary monorepo foundation; add tenant RLS/scoping for new tables. |
| **Real-Time AI Voice Pipeline (STT→LLM→TTS & Realtime S2S)** | Yes | `dograh-main` + `pipecat-main` | `dograh-main/api/services/pipecat/` (`pipeline_builder.py`, `run_pipeline.py`, `fallback_llm.py`, `tts_cache/`, `realtime/`), `pipecat-main/src/pipecat/services/` | **REUSE** | Pin/sync Pipecat v1.17+ providers; add Bangla (`bn`/`bn-BD`) language presets for Deepgram Nova-3, Azure `bn-BD`, Google Chirp 2, ElevenLabs v3, Gemini Live. |
| **Visual AI Agent / Workflow Builder** | Yes | `dograh-main` | `api/services/workflow/` (`pipecat_engine.py`, `workflow_graph.py`), `ui/src/app/workflow/` | **REUSE** | Simplify onboarding with CallPilot AI Bangladesh templates (Bank, MFS, Hospital, E-commerce). |
| **VAD, Barge-In, Noise Suppression & AMD** | Yes | `dograh-main` + `pipecat-main` | `dograh-main/api/services/pipecat/run_pipeline.py`, `api/native/rnnoise/`, `processors/answer_supervisor.py`, `pipecat-main/src/pipecat/extensions/voicemail/` | **REUSE** | Tune endpointing/VAD timeouts for Bangla/Banglish conversational cadence. |
| **Self-Hosted SIP Trunking & Bangladesh IPTSP Switch** | Yes | `ai-native-callcenter-main` | `freeswitch/Dockerfile`, `freeswitch/conf/sip_profiles/{external,internal}.xml`, `freeswitch/scripts/aicc_{inbound,outbound,did_route,queue}.lua` | **ADAPT** | Deploy as standalone FreeSWITCH container; parameterize per-tenant IPTSP SIP gateways, DIDs, and ESL/media bridge to Dograh FastAPI + Pipecat. |
| **Cloud Telephony & WebRTC Signaling** | Yes | `dograh-main` | `api/services/telephony/providers/`, `api/routes/webrtc_signaling.py`, `api/routes/turn_credentials.py`, `config/coturn/` | **REUSE** | Retain Twilio/Telnyx/Plivo/WhatsApp for international expansion; add `freeswitch_esl` provider adapter alongside existing `ari/` provider. |
| **AI-to-Human Call Transfer (Cold & Warm)** | Yes | `dograh-main` + `ai-native-callcenter-main` | `dograh-main/api/services/telephony/call_transfer_manager.py`, `api/services/workflow/transfer_introduction.py`, `ai-native-callcenter-main/internal/telephony/transfer.go` | **ADAPT** | Bridge Pipecat call leg to FreeSWITCH `mod_callcenter` queue via ESL `uuid_transfer` / SIP REFER, passing AI transcript + CRM context to Agent Desktop. |
| **Human Agent Contact Center (Desktop, Queues, States, Supervisor)** | Partial (Go/React) | `ai-native-callcenter-main` | `internal/agents/state.go`, `internal/telephony/{tiers,members,waiting}.go`, `internal/httpapi/call_handlers.go`, `web/src/routes/_app.{agent,supervisor}.*.tsx` | **ADAPT / REBUILD in FastAPI+Next.js** | Port state machine, queue strategies, ACW wrap-ups, and Listen/Whisper/Barge ESL commands into Dograh FastAPI + Next.js; embed `SIP.js` WebRTC softphone (removing Chrome extension dependency). |
| **CRM (Customers, Profiles, History, Tickets, Notes, Screen-Pop)** | No | None (reference `Aiva-main` + `ai-native-callcenter`) | Reference: `Aiva-main/lib/callerMemory.ts`, `ai-native-callcenter-main/internal/store/migrations/00011_contacts.sql` | **BUILD** | Build multi-tenant `customers`, `tickets`, `customer_notes`, `segments` tables + REST APIs + Next.js CRM UI + auto screen-pop & returning-caller memory injection into AI prompts. |
| **Outbound Campaign Engine, Retries & Circuit Breaker** | Yes | `dograh-main` | `api/services/campaign/` (`campaign_orchestrator.py`, `campaign_call_dispatcher.py`, `campaign_retry.py`, `circuit_breaker.py`), `api/tasks/campaign_tasks.py` | **REUSE + ADAPT** | Add `.xlsx` Excel parser (reference `ai-native-callcenter-main/web/src/lib/xlsx.ts`), Bangladesh calling-hour windows, and DND/Consent pre-dial filter. |
| **DNC / DND Registry & Consent Management** | Partial | `ai-native-callcenter-main` | `internal/store/migrations/00036_do_not_call_numbers.sql`, `internal/httpapi/dnc_handlers.go` | **ADAPT + BUILD** | Port `dnc_numbers` with `organization_id` scoping into Dograh; **build** `customer_consents` ledger (PDPA 2026) and enforce both in `CampaignCallDispatcher`. |
| **Call Recording, Transcription, AI Summaries, Sentiment & QA** | Yes | `dograh-main` + `Aiva-main` | `dograh-main/api/services/pipecat/call_audio_buffer.py`, `api/services/workflow/{disposition_extraction.py,qa/analysis.py}`, `Aiva-main/lib/insights.ts` | **REUSE + ADAPT** | Extend `workflow_completion.py` with structured sentiment/summary/action-items schema (from `Aiva-main/lib/insights.ts`), Bangla transcription support, and 6-month+ BTRC retention tagging. |
| **Knowledge Base (PDF/DOCX, FAQ, `pgvector` RAG)** | Partial | `dograh-main` + `Aiva-main` | `dograh-main/api/routes/knowledge_base.py`, `api/db/knowledge_base_client.py`, `api/services/gen_ai/embedding/`, `api/services/workflow/tools/knowledge_base.py`, `Aiva-main/lib/faqSuggest.ts` | **ADAPT** | Replace MPS call in `api/tasks/knowledge_base_processing.py` with local `pymupdf`/`python-docx` chunker; add structured `faqs` CRUD table + FAQ-gap suggestion job. |
| **Granular RBAC & Audit Logs** | Partial | `ai-native-callcenter-main` | `internal/store/migrations/00005_call_ledger.sql` (`audit_logs`), `internal/httpapi/grants.go` | **BUILD / ADAPT** | Add `organization_members` (roles: `SUPER_ADMIN`, `ORG_ADMIN`, `SUPERVISOR`, `AGENT`, `ANALYST`), FastAPI permission dependencies, and `audit_logs` table in Dograh. |
| **SaaS Subscriptions, Usage Metering & Local BD Billing** | Partial | `dograh-main` | `api/db/models.py` (`OrganizationUsageCycleModel`), `api/services/{quota_service.py,workflow_run_billing.py}`, `ui/src/app/{billing,usage,superadmin}/` | **ADAPT + BUILD** | Replace external `mps_billing.py` with native subscription plans, BDT/USD usage ledger, and **SSLCommerz** + **bKash Tokenized Checkout** (+ Stripe optional) webhooks. |
| **Predictive Dialer (Human-Paced)** | Proprietary only | None usable (`easycallcenter365` rejected) | N/A | **DEFER (Post-MVP)** | MVP ships AI capacity-paced + progressive dialer; build compliant predictive dialer in Phase 2+ after validating Bangladesh DND/BTRC limits. |

---

## 6. Selected Repositories & Justification

1. **Primary Foundation: `dograh-main` (v1.53.0, BSD 2-Clause)**
   - **Justification:** Satisfies 7/7 selection criteria — production-ready (484 tests, Alembic, Helm, Prometheus/Langfuse), clean BSD-2-Clause license, active development (v1.53.0 released Nov 2026), native multi-tenancy, modern Python/Next.js stack that a small team can maintain without polyglot backend overhead, and already integrates Pipecat + `pgvector` + Redis/ARQ + MinIO.
2. **Core Voice Library: `pipecat-main` (v1.17.0, BSD 2-Clause)**
   - **Justification:** Already Dograh's native voice runtime; BSD-2-Clause; broadest STT/TTS/LLM/Realtime S2S matrix (essential for testing and switching Bangla providers without lock-in); production-grade turn-taking and observability.
3. **Telephony Edge & Contact Center Blueprint: `ai-native-callcenter-main` (v0.9.4, Apache 2.0)**
   - **Justification:** Its `freeswitch/` Docker image and Lua scripts are battle-tested for carrier SIP trunking, `mod_callcenter` ACD queues, call recording, and Listen/Whisper/Barge — solving Dograh's biggest gap (human contact center + self-hosted IPTSP SIP). Running FreeSWITCH as a single edge container while porting its contact-center DB/API patterns into FastAPI avoids maintaining both Go and Python application backends.
4. **Utility Patterns: `Aiva-main` (v0.3.0, MIT)**
   - **Justification:** Zero-friction MIT license; clean, focused patterns for returning-caller memory, FAQ-gap mining, and structured call insights.
5. **Why `agents-main` (LiveKit Agents) is Deferred:** Adding LiveKit Server + LiveKit SIP + LiveKit Agents alongside Dograh's Pipecat runtime would double infrastructure complexity and introduce LiveKit's proprietary `MODEL_LICENSE` constraints. Pipecat + FreeSWITCH already achieves self-hosted SIP, WebRTC, and low-latency AI voice with 100% permissive BSD/Apache licensing.
6. **Why `easycallcenter365-master` is Rejected:** Commercial proprietary license blocks reuse outright; EOL Java 8 / Spring Boot 2.3 / `fastjson 1.1.43` RCE vulnerabilities make it a security liability; missing GUI and FreeSWITCH binary modules.

---

## 7. Independent Technical Research (Verified Facts vs. Recommendations)

*Research Date: 2026-12-05. Official vendor documentation and regulatory portals were consulted.*

### 7.1 Telephony & Media Infrastructure Comparison

| Technology | License | Self-Hosted | Concurrency / Latency | Bangladesh IPTSP SIP Fit | Human ACD + AI Bridge | Verdict |
|---|---|---|---|---|---|---|
| **FreeSWITCH** (MPL 1.1) | Open Source | Yes (Docker/VM) | Thousands of concurrent channels per node; carrier-grade | **Excellent** — native Sofia SIP trunks, IP/digest auth, G.711/Opus, BTRC-compliant CDRs & recording | **Excellent** — built-in `mod_callcenter`, `eavesdrop` (Listen/Whisper/Barge), `mod_audio_stream` / SIP bridge to Pipecat | **RECOMMENDED (Primary Switch)** |
| **Asterisk (PJSIP + ARI)** | GPLv2 | Yes | Moderate (thread-per-channel); heavier under high load | Good — widely used by BD call centers; Dograh already has `ari_manager.py` | Good for basic queues; ARI audio streaming is more rigid than FreeSWITCH | **Supported Fallback** (already in Dograh) |
| **LiveKit Server + SIP** | Apache 2.0 | Yes (Go binary + Redis) | Very high WebRTC SFU scaling; sub-100ms media | Good (SIP trunking via `lk sip`), but lacks built-in traditional PBX/ACD queues (`mod_callcenter`) | Requires custom queue/supervisor build or pairing with FreeSWITCH anyway | **Defer to Phase 2+** (Optional SFU upgrade) |
| **Pipecat `SIPTransport` (`baresip`)** | BSD 2-Clause | Yes | 1 call per transport instance; low latency | Good for direct AI legs behind FreeSWITCH, not a multi-tenant PBX/ACD switch | Bridges AI legs cleanly behind FreeSWITCH | **USE for AI Leg Media Bridge** |

### 7.2 Bangla, English & Banglish Voice AI Providers

> **Critical Warning (Verified 2026-12-05):** Do **NOT** assume popular Western voice providers support Bangla! Specifically, **ElevenLabs `eleven_multilingual_v2` (29 languages) and `eleven_flash_v2_5` (32 languages) do NOT include Bengali (`bn`)** per official ElevenLabs documentation. Only **ElevenLabs v3 / v3 Conversational** and **Scribe v1 (STT)** support Bengali.

| Layer | Provider / Model | Verified Bangla (`bn` / `bn-BD`) Support | Banglish (Code-Switching) Fit | Self-Hostable? | Latency & Cost Tier | Recommendation |
|---|---|---|---|---|---|---|
| **STT** | **Deepgram Nova-3 (`language=bn`)** | **Verified YES** — production streaming & batch, smart formatting, diarization, keyterm prompting | Good (requires benchmark testing on BD Banglish audio) | Enterprise self-host available | Ultra-low (~150–300ms); $$ | **Primary Streaming STT (Bangla/EN)** |
| **STT** | **Google Cloud STT v2 (Chirp / Chirp 2, `bn-BD`)** | **Verified YES** — explicit Bangladesh locale `bn-BD` | Strong on South Asian code-switching (**REQUIRES BENCHMARK**) | Cloud only | Low–Medium; $$ | **Secondary / Fallback STT** |
| **STT** | **Azure AI Speech STT (`bn-BD`)** | **Verified YES** — explicit Bangladesh locale `bn-BD`, real-time + custom speech | Good; supports custom acoustic/language adaptation | Containerized on-prem option | Low; $$ | **Enterprise / On-Prem Option** |
| **STT** | **Faster-Whisper (Self-Hosted)** | Supports `bn` (Whisper large-v3), but streaming latency & BD accent WER vary | Moderate; higher latency than Deepgram | **Yes (GPU)** | Medium–High (500ms+); GPU cost | **Post-call batch / privacy fallback** |
| **TTS** | **Azure AI Speech Neural (`bn-BD-NabanitaNeural`, `bn-BD-PradeepNeural`)** | **Verified YES** — **dedicated Bangladesh (`bn-BD`) accent** (distinct from `bn-IN` West Bengal accent!) | Good via SSML `<lang xml:lang="en-US">` switching | Containerized on-prem option | Low (~150–250ms); $–$$ | **Primary Production Bangla TTS** |
| **TTS** | **Google Cloud TTS (`bn-IN` / Chirp HD)** | Verified Bengali voices (verify `bn-BD` vs `bn-IN` accent acceptability in BD) | Good | Cloud only | Low; $–$$ | **Fallback TTS** |
| **TTS** | **ElevenLabs v3 / v3 Conversational** | **Verified YES** (v3 only; NOT v2/Flash v2.5) | Very natural prosody (**REQUIRES LATENCY/COST BENCHMARK**) | Cloud only | Medium; $$$ | **Premium Tier TTS (Optional)** |
| **S2S (Native Audio)** | **Google Gemini Live API (`bn-BD`)** | **Verified YES** — native `bn-BD` multimodal audio-to-audio | **Best-in-class for Banglish code-switching** (end-to-end audio tokens; watch tool-call parsing) | Cloud only | Ultra-low (~300–500ms E2E); $$–$$$ | **Primary Banglish / Low-Latency Mode** |
| **S2S (Native Audio)** | **OpenAI Realtime API** | Multilingual (requires strict system prompt to avoid English drift/transliteration) | Good, though BD accent naturalness **REQUIRES VALIDATION** | Cloud only | Ultra-low; $$$ | **Premium / English-Heavy Mode** |
| **LLM (Cascade)** | **Gemini 2.5 Flash / GPT-4o-mini / Claude 3.5–4 Haiku/Sonnet** | Strong Bangla + Banglish reasoning & JSON tool calling | Very strong with explicit Banglish system prompt rules | Cloud (Ollama/vLLM self-host for Llama/Qwen) | Low TTFT (~200–400ms); $–$$ | **Primary Cascade LLMs (with `fallback_llm.py`)** |

*Note: All Bangla/Banglish WER (Word Error Rate) and Bangladesh-accent naturalness metrics **REQUIRE EMPIRICAL BENCHMARKING** using real Bangladeshi phone audio (8kHz G.711 PSTN) during Phase 2 Week 1 before locking default tenant presets.*

### 7.3 Vector Database, Queues & Analytics
- **Vector DB:** **PostgreSQL 17 + `pgvector`** (already in Dograh). Eliminates operating a separate Qdrant/Weaviate cluster; supports tenant-filtered HNSW indexes (`WHERE organization_id = $1`) cleanly up to millions of chunks.
- **Message Queue & Cache:** **Redis 7 + ARQ** (already in Dograh) for async jobs, concurrency semaphores, circuit breakers, TTS caching, and pub/sub real-time event fanout to Agent Desktops.
- **Real-Time Analytics:** PostgreSQL materialized views / indexed CDR rollups + Redis live counters (active calls, queue wait times, agent presence) + OpenTelemetry/Prometheus for infrastructure telemetry. Avoid ClickHouse/Kafka until >100k calls/day.

---

## 8. Technology Stack Recommendation

| Layer | Recommended Stack | Source / Justification |
|---|---|---|
| **Frontend** | **Next.js 15 (App Router), React 19, TypeScript 5, Tailwind CSS v4, Radix UI / shadcn, `@xyflow/react`, Recharts, Zustand, `SIP.js` (WebRTC Softphone)** | Reused from `dograh-main/ui/`; `SIP.js` added for zero-extension in-browser WebRTC calling to FreeSWITCH WSS. |
| **Backend API & Control Plane** | **Python 3.13, FastAPI 0.135+, Uvicorn, SQLAlchemy 2.0 (async) + `asyncpg`, Alembic, Pydantic v2** | Reused from `dograh-main/api/`; unified single backend language for SaaS, CRM, Contact Center, and AI Voice. |
| **AI Voice Engine** | **Pipecat (`pipecat-ai` v1.17+)** — Cascade (Deepgram Nova-3 / Azure `bn-BD` / Google Chirp 2 + Gemini/OpenAI/Claude + Azure `bn-BD` TTS) & Native S2S (Gemini Live API) | Reused from `dograh-main` + `pipecat-main`; provider-agnostic with bounded-race fallback and Redis TTS caching. |
| **Telephony Switch** | **FreeSWITCH** (Dockerized, Sofia SIP, `mod_callcenter`, `mod_audio_stream`, Lua scripts, ESL) + **Coturn** (TURN) | Adapted from `ai-native-callcenter-main/freeswitch/`; carrier-grade Bangladesh IPTSP SIP trunking + human ACD queues. |
| **Database & Vector Store** | **PostgreSQL 17 + `pgvector`** | Reused from `dograh-main`; single ACID + vector store with strict `organization_id` tenant isolation. |
| **Cache, Queues & Pub/Sub** | **Redis 7 + ARQ** | Reused from `dograh-main`; async jobs, concurrency limits, circuit breakers, live SSE/WS pub/sub. |
| **Object Storage** | **MinIO (Self-Hosted) / AWS S3 / Cloudflare R2** | Reused from `dograh-main`; encrypted call recordings (6-month+ retention), KB docs, CDR exports. |
| **Local KB Parser** | **`pymupdf` (PDF) + `python-docx` (DOCX) + `tiktoken`/recursive chunker** | Replaces Dograh's external MPS parser so CallPilot AI is 100% self-hostable. |
| **Observability** | **Loguru (JSON), OpenTelemetry, Prometheus/Grafana, Sentry, Langfuse (optional)** | Reused from `dograh-main` & `pipecat-main`. |
| **Local BD Billing** | **SSLCommerz API + bKash Tokenized Checkout API** (+ Stripe for international) | Built natively in FastAPI replacing Dograh's external `mps_billing.py`. |

---

## 9. Unified Architecture & Service Boundaries

### Service Boundary Philosophy (Small-Team Maintainable Modular Monolith + Telephony Edge)
To avoid microservice sprawl while preserving media-plane reliability, CallPilot AI runs as **4 logical containers** plus **3 stateful backing stores**:

1. **Core SaaS API & Voice Runtime (`callpilot-api` — FastAPI + Pipecat):**
   - **Inside Main App:** Multi-tenant Auth/RBAC, Organizations, CRM (Customers/Tickets/Notes), Knowledge Base API, Campaigns API, Call Intelligence API, Billing/Subscriptions, Human Contact Center Control Plane (Agent state, Queue management, FreeSWITCH ESL client, WebSocket/SSE hub), and Pipecat AI voice session workers.
   - *Scaling note:* In production, deploy `callpilot-api` as two horizontally scalable deployments from the **same codebase/image**: `api-web` (REST/WS/SSE) and `api-voice` (Pipecat media workers) so heavy audio sessions never starve dashboard HTTP requests.
2. **Background Workers (`callpilot-worker` — ARQ + Campaign Orchestrator):**
   - Same Python codebase; runs KB document parsing & embedding, post-call transcription/summary/sentiment/QA, webhook delivery, outbound campaign pacing (`CampaignOrchestrator`), DND/Consent checks, recording retention sweeps, and recurring billing renewals.
3. **Frontend (`callpilot-ui` — Next.js 15):**
   - Single responsive SaaS web app serving Org Admins, Supervisors, Human Agents (with embedded `SIP.js` WebRTC softphone), and Super Admins.
4. **Telephony Switch (`callpilot-freeswitch` — FreeSWITCH + Lua + Coturn):**
   - Independent telephony edge container. Terminates BTRC-licensed Bangladesh IPTSP SIP trunks, routes inbound DIDs, handles outbound PSTN dialing, runs `mod_callcenter` human agent queues, handles SIP WSS for browser softphones, executes supervisor Listen/Whisper/Barge, records dual-channel audio to MinIO/S3, and bridges AI calls to `callpilot-api` Pipecat workers.
5. **Backing Infrastructure:** **PostgreSQL 17 (`pgvector`)**, **Redis 7**, **MinIO / S3**.

---

## 10. System Diagrams

### 10.1 High-Level System Architecture

```mermaid
flowchart TB
    subgraph External["External Networks & Providers"]
        PSTN["Bangladesh PSTN / Mobile Networks"]
        IPTSP["BTRC-Licensed IPTSP SIP Trunks"]
        CloudTel["Global Telephony (Twilio/Telnyx - Optional)"]
        AIProv["AI Providers (Deepgram, Azure bn-BD, Google Chirp/Gemini, OpenAI, Claude)"]
        PayGW["Payment Gateways (SSLCommerz, bKash, Stripe)"]
    end

    subgraph Users["Browser Clients"]
        AdminUI["Org Admin / Super Admin"]
        AgentUI["Human Agent Desktop + SIP.js WebRTC Softphone"]
        SupUI["Supervisor Console (Monitor/Whisper/Barge)"]
    end

    subgraph Platform["CallPilot AI Platform (Docker / Kubernetes)"]
        Nginx["Reverse Proxy / TLS Termination (Nginx / Traefik)"]
        UI["Next.js 15 Frontend (callpilot-ui)"]
        
        subgraph CorePy["Python Modular Backend (Dograh Base)"]
            API["FastAPI Control Plane + WS/SSE Hub"]
            Voice["Pipecat AI Voice Workers"]
            Worker["ARQ Workers + Campaign Orchestrator"]
        end

        subgraph TelEdge["Telephony Edge (Adapted from AI-Native-CC)"]
            FS["FreeSWITCH (Sofia SIP, mod_callcenter, ESL, WSS)"]
            Coturn["Coturn TURN/STUN Server"]
        end

        subgraph Data["Data & Storage Layer"]
            PG[("PostgreSQL 17 + pgvector")]
            Redis[("Redis 7 (ARQ, Concurrency, Pub/Sub, TTS Cache)")]
            S3[("MinIO / S3 (Recordings, KB Docs, CDRs)")]
        end
    end

    PSTN <--> IPTSP
    IPTSP <-->|SIP / RTP| FS
    CloudTel <-->|WebSocket Media| Voice
    Users <-->|HTTPS / WSS| Nginx
    Nginx <--> UI
    Nginx <--> API
    AgentUI <-->|SIP over WSS / WebRTC| FS
    AgentUI <-->|ICE / TURN| Coturn
    FS <-->|ESL Events & Commands| API
    FS <-->|SIP / Audio Stream| Voice
    Voice <-->|Streaming Audio/Text| AIProv
    API <--> PG
    API <--> Redis
    API <--> S3
    Worker <--> PG
    Worker <--> Redis
    Worker <--> S3
    Worker <-->|Outbound Originate via ESL| FS
    API <--> PayGW
    FS -->|Upload Recordings| S3
```

### 10.2 Component Interaction Diagram

```mermaid
flowchart LR
    UI["Next.js 15 UI"] -->|REST / JWT| Auth["Auth & RBAC Middleware"]
    UI <-->|SSE / WS| Hub["Real-Time Event Hub (Redis Pub/Sub)"]
    Auth --> OrgSvc["Tenant & Billing Svc"]
    Auth --> CRMSvc["CRM & Ticketing Svc"]
    Auth --> KBSvc["Knowledge Base Svc"]
    Auth --> CampSvc["Campaign & DND/Consent Svc"]
    Auth --> CCSvc["Contact Center & Agent Svc"]
    
    KBSvc -->|Enqueue Parse/Embed| ARQ["ARQ Worker"]
    CampSvc -->|Schedule Batch| Orch["Campaign Orchestrator"]
    Orch -->|Check DND/Consent/Quota| PG[("PostgreSQL 17")]
    Orch -->|Reserve Slot| Redis[("Redis 7")]
    Orch -->|Originate Call| ESL["FreeSWITCH ESL Client"]
    
    CCSvc <-->|Agent State / Queue / Monitor| ESL
    ESL <-->|Events| Hub
    
    Voice["Pipecat Voice Pipeline"] -->|RAG Tool| KBSvc
    Voice -->|Caller Memory & Ticket Tool| CRMSvc
    Voice -->|Transfer Request| CCSvc
    Voice -->|End-of-Call Job| ARQ
    ARQ -->|Summary / Sentiment / QA| PG
```

### 10.3 AI Call Lifecycle Diagram

```mermaid
stateDiagram-v2
    [*] --> Ringing: Inbound DID or Outbound Originate
    Ringing --> Answered: Caller/Callee Picks Up
    Ringing --> Failed_NoAnswer: Timeout / Busy / Carrier Reject
    Failed_NoAnswer --> RetryScheduled: Campaign Retry Policy
    RetryScheduled --> [*]

    Answered --> RecordingDisclosure: Play Mandatory BD Recording Notice
    RecordingDisclosure --> AI_Greeting: Load Tenant Prompt + Caller Memory
    AI_Greeting --> Listening: Silero VAD + Smart Turn V3 Active

    Listening --> Processing: End-of-Turn Detected
    Processing --> ToolExecution: RAG Lookup / CRM Query / Booking
    ToolExecution --> Processing: Tool Result Returned
    Processing --> Speaking: Stream TTS (Azure bn-BD / Gemini Live)
    Speaking --> Listening: Barge-In Interruption or Utterance Complete

    Processing --> HumanHandoff: Escalation Trigger / Transfer Tool
    HumanHandoff --> QueuedForAgent: FreeSWITCH mod_callcenter + Screen-Pop
    QueuedForAgent --> HumanActive: Agent Answers on SIP.js Softphone
    HumanActive --> ACW_WrapUp: Call Ends -> Agent Disposes + AI Draft
    ACW_WrapUp --> PostCallIntelligence

    Speaking --> CallEnded: Goodbye / Hangup
    Listening --> CallEnded: Caller Hangup / Silence Timeout
    CallEnded --> PostCallIntelligence: ARQ Job (Transcript, Summary, Sentiment, QA, Billing)
    PostCallIntelligence --> [*]
```

### 10.4 Inbound Call Flow

```mermaid
sequenceDiagram
    participant Caller as Customer (BD PSTN)
    participant IPTSP as BD IPTSP SIP Trunk
    participant FS as FreeSWITCH Edge
    participant API as FastAPI Control Plane
    participant AI as Pipecat AI Agent
    participant DB as PostgreSQL + pgvector

    Caller->>IPTSP: Dials Tenant Hotline / DID
    IPTSP->>FS: SIP INVITE (DID + Caller ID)
    FS->>API: Lookup DID -> Tenant, Routing Rule, Caller Profile
    API->>DB: Fetch Org, AI Agent Config, CRM Customer & Memory
    DB-->>API: Tenant Config + Returning Caller Context
    API-->>FS: Route to AI Bot (Record=ON, Disclosure=ON)
    FS->>Caller: 200 OK + Recording Consent Announcement (Bangla/EN)
    FS->>AI: Bridge Audio Stream (SIP/RTP or WS)
    loop Real-Time Conversation (Bangla / English / Banglish)
        Caller->>AI: Speech Audio
        AI->>DB: Optional RAG Vector Search / CRM Tool Call
        AI->>Caller: Streaming Bangla/Banglish Voice Response
    end
    Caller->>FS: SIP BYE
    FS->>API: ESL CHANNEL_HANGUP_COMPLETE + CDR + Recording URL
    API->>DB: Save CDR, Enqueue ARQ Post-Call Intelligence & Usage Metering
```

### 10.5 Outbound Campaign Call Flow

```mermaid
sequenceDiagram
    participant Admin as Org Admin
    participant API as FastAPI + ARQ
    participant Orch as Campaign Orchestrator
    participant Redis as Redis (Concurrency + CB)
    participant FS as FreeSWITCH Edge
    participant AI as Pipecat AI Agent
    participant Callee as Customer Phone

    Admin->>API: Upload CSV/Excel + Select AI Agent + Schedule
    API->>Orch: Enqueue Campaign Contacts
    Orch->>Orch: Filter DND Registry + Verify Consent + Calling Hours (BD Time)
    Orch->>Redis: Check Circuit Breaker & Reserve Org Concurrency Slot
    Orch->>FS: ESL Originate via Tenant IPTSP Trunk
    FS->>Callee: SIP INVITE (Authorized CLID)
    Callee-->>FS: 200 OK (Answered)
    FS->>AI: Attach Pipecat + AnswerSupervisor (AMD)
    alt Voicemail / Machine Detected
        AI->>FS: Leave Message or Hangup + Mark Retry
    else Human Answered
        AI->>Callee: Play Disclosure + Personalized Bangla/EN Pitch
        AI->>API: Capture Disposition / Opt-Out (Auto-Add to DND if Requested)
    end
    FS->>API: Hangup + CDR -> Release Redis Slot -> Run Post-Call QA & Billing
```

### 10.6 AI-to-Human Handoff Flow

```mermaid
sequenceDiagram
    participant Caller as Customer
    participant AI as Pipecat AI Agent
    participant API as FastAPI Contact Center Svc
    participant FS as FreeSWITCH (mod_callcenter)
    participant Agent as Human Agent Desktop (SIP.js)

    Caller->>AI: "Amar bKash transaction fail hoyeche, human er sathe kotha bolbo"
    AI->>API: Invoke transfer_to_human(queue="MFS_Support", summary, transcript)
    API->>API: Create/Update CRM Context + Publish Handover Payload via Redis Pub/Sub
    AI->>Caller: "Apnake ekjon agent er kache transfer korchi, doya kore opeksha korun."
    API->>FS: ESL uuid_transfer(caller_uuid -> tenant_queue)
    FS->>Caller: Play Hold Music while Queueing
    FS->>Agent: SIP INVITE over WSS (Ring SIP.js Softphone)
    API-->>Agent: Push Screen-Pop (Customer Profile + AI Transcript + Summary + Sentiment)
    Agent->>FS: Answer Call (200 OK)
    FS-->>Caller: Bridge Audio (Caller <-> Human Agent)
    Note over Agent: Agent has Hold / Mute / DTMF / Transfer; Supervisor can Listen/Whisper/Barge
    Caller->>FS: Hangup
    API-->>Agent: Trigger ACW Wrap-Up with AI-Drafted Disposition & Notes
```

### 10.7 Multi-Tenant Data Flow & Isolation

```mermaid
flowchart TB
    Req["Incoming Request (JWT / X-API-Key / SIP DID)"] --> Resolver["Tenant Context Resolver"]
    Resolver -->|Extract & Verify| OrgCtx["org_id + user_role + permissions"]
    
    OrgCtx --> PG_Query["SQLAlchemy Session (Mandatory organization_id filter + PG RLS)"]
    OrgCtx --> PG_Vec["pgvector RAG Search (WHERE organization_id = :org_id)"]
    OrgCtx --> Redis_Key["Redis Keys Namespaced: tenant:{org_id}:*"]
    OrgCtx --> S3_Path["MinIO/S3 Prefix: /{org_id}/recordings/ & /{org_id}/kb/"]
    OrgCtx --> FS_Ctx["FreeSWITCH Dialplan Context & Queue: org_{org_id}_*"]
    
    PG_Query --> Audit["Immutable Audit Log (org_id, actor_id, action, ip, timestamp)"]
```

---

## 11. Final Feature List (Prioritized for Practical Execution)

### 11.1 Core Platform Features

| # | Feature | What It Does & Why Needed | Source Repo & Decision | Key Modifications / Dependencies | Target |
|---|---|---|---|---|---|
| 1 | **AI Voice Calling** | Real-time inbound/outbound voice conversations with VAD, barge-in, tool calling, and flow builder. Core value prop. | `dograh-main` + `pipecat-main` (**REUSE**) | Add Bangla/Banglish presets (Deepgram Nova-3, Azure `bn-BD`, Gemini Live); keep visual flow builder. | **MVP** |
| 2 | **Telephony Management** | SIP trunk/IPTSP registration, DID routing, outbound CLID, concurrency limits, WebRTC softphone transport. | `ai-native-callcenter` (`freeswitch/`) + `dograh-main` (**ADAPT**) | Multi-tenant FreeSWITCH gateways/DIDs + ESL adapter in FastAPI + Coturn. | **MVP** |
| 3 | **Human Agent Contact Center** | Live agent desktop, embedded `SIP.js` softphone, Ready/Break/ACW states, ACD queues, Hold/Mute/Transfer, AI-to-human handoff. | `ai-native-callcenter` patterns (**ADAPT/REBUILD** in FastAPI+Next.js) | Build on Dograh's Next.js 15 + FastAPI + FreeSWITCH `mod_callcenter`. | **MVP** |
| 4 | **CRM & Ticketing** | Customer profiles, unified call history, support tickets, agent notes, automatic screen-pop, returning-caller memory. | **BUILD** (ref `Aiva-main/lib/callerMemory.ts`) | Multi-tenant `customers`, `tickets`, `customer_notes` tables + CRM UI + AI prompt injection. | **MVP** |
| 5 | **Campaign Management** | CSV/Excel bulk upload, scheduled outbound AI campaigns, retries, calling windows, circuit breaker, live progress. | `dograh-main` (**REUSE**) + `ai-native-callcenter` `.xlsx` (**ADAPT**) | Add `.xlsx` parser, BD time-zone calling hours, DND/Consent pre-dial filter. | **MVP** |
| 6 | **Call Intelligence** | Dual-channel recordings (MinIO/S3), transcripts, AI summaries, sentiment, call outcomes, disposition codes. | `dograh-main` (**REUSE**) + `Aiva-main/lib/insights.ts` (**ADAPT**) | Add Bangla post-call summary/sentiment prompt + 6-month retention metadata. | **MVP** |
| 7 | **Knowledge Base & RAG** | PDF/DOCX upload, FAQ management, local chunking/embedding into `pgvector`, semantic RAG tool for AI agents. | `dograh-main` (**ADAPT**) + `Aiva-main/lib/faqSuggest.ts` (**ADAPT**) | Replace external MPS parser with local `pymupdf`/`python-docx`; add FAQ table. | **MVP** |
| 8 | **Analytics & Reporting** | Dashboard KPIs (call volume, AI resolution rate, human AHT, missed calls, campaign performance, agent stats) + CSV export. | `dograh-main` (**REUSE**) + **BUILD** agent/queue rollups | Extend `api/routes/reports.py` with human agent & queue SLA metrics. | **MVP** |
| 9 | **Multi-Tenant SaaS & Auth** | Organizations, email/password + JWT auth, 5-role RBAC, API keys, usage tracking, Super Admin panel, immutable audit logs. | `dograh-main` (**REUSE**) + `ai-native-callcenter` audit/RBAC (**ADAPT**) | Add `organization_members` RBAC + `audit_logs` table + Super Admin org lifecycle. | **MVP** |
| 10 | **Subscription & Billing** | Plan tiers, minute/seat/AI-token metering, automated invoices, SSLCommerz + bKash Tokenized Checkout. | `dograh-main` usage (**ADAPT**) + **BUILD** local billing | Replace external `mps_billing.py` with native subscription state machine + BD gateways. | **MVP (Phase 6)** |

### 11.2 Bangladesh-Specific Features
- **Bangla, English & Banglish Voice Presets (MVP):** Pre-configured Deepgram Nova-3 (`bn`) / Azure `bn-BD` / Google Chirp 2 (`bn-BD`) STT + Azure `bn-BD-NabanitaNeural`/`PradeepNeural` TTS + Gemini Live Banglish mode with code-switching prompt guardrails.
- **Legal BD IPTSP SIP Trunking & CDR Archival (MVP):** FreeSWITCH Sofia gateway templates for Bangladesh IPTSPs (e.g., Brilliant/InterCloud, AmberIT, Link3, Agni, BTCL-interconnected trunks), strict E.164 `+880` normalization, mandatory pre-call recording disclosure playback, and automated ≥6-month CDR + audio archival policy.
- **DND Registry & PDPA 2026 Consent Ledger (MVP):** Per-tenant + global opt-out `dnc_numbers` table, automated voice opt-out detection (*"ar call diben na"* → instant DND), and `customer_consents` audit log.
- **Local Payment Integration (MVP Phase 6):** BDT pricing, VAT/Mushak invoice fields, SSLCommerz & bKash Tokenized Checkout recurring billing.
- **Local Vertical Business Templates (MVP):** Pre-built AI workflow templates for Bangladesh Banks/MFS (card block, transaction status), E-commerce (COD order confirmation), and Hospitals/Clinics (appointment booking adapting `Aiva-main/lib/slots.ts`).

### 11.3 Advanced / Deferred Features (Post-MVP — Phase 2+)
- **Predictive Dialer (Human-Paced):** Deferred until post-MVP; MVP provides AI capacity-paced + progressive dialing.
- **Supervisor Live Listen / Whisper / Barge:** Core FreeSWITCH `eavesdrop` hook wired in Phase 3; advanced live-transcript supervisor coaching & automated AI QA scorecards deferred to Post-MVP.
- **Advanced RAG (Hybrid BM25 + Reranking, Website Crawling, Multi-KB Routing):** MVP uses `pgvector` cosine similarity + FAQ table.
- **Omnichannel Messaging (WhatsApp Business Chat, Facebook Messenger, Web Chat):** Dograh includes WhatsApp voice; full omnichannel inbox deferred to Post-MVP.
- **External CRM Sync Connectors (HubSpot, Salesforce, Zoho, Shopify/WooCommerce):** MVP provides outbound webhooks + HTTP/MCP tools; native OAuth connectors deferred to Post-MVP.
- **LiveKit SFU Migration:** Deferred unless browser WebRTC concurrency exceeds single-node FreeSWITCH WSS + Coturn capacity.

---

## 12. MVP Scope vs. Deferred Features

- **MVP Goal:** A working, multi-tenant, self-hostable Bangladesh AI + Human Hybrid Contact Center SaaS where an organization can sign up, connect a BD IPTSP SIP trunk, upload PDF/FAQ knowledge, launch a Bangla/English/Banglish AI voice agent, handle inbound/outbound calls with CRM screen-pop and seamless handoff to human agents in a browser softphone, run DND-compliant CSV/Excel campaigns, review recordings/transcripts/AI summaries, and pay via SSLCommerz/bKash.
- **Explicitly Deferred to v1.1 / Phase 2+:** Human-paced predictive dialer, omnichannel chat/Messenger inbox, native third-party CRM OAuth apps, custom voice cloning, automated real-time supervisor AI whisper coaching, multi-region active-active FreeSWITCH clustering.

---

## 13. Database Planning (PostgreSQL 17 + `pgvector`)

Build directly on Dograh's Alembic migration chain (`api/alembic/versions/`), preserving its core tables (`organizations`, `users`, `workflows`, `workflow_runs`, `campaigns`, `queued_runs`, `knowledge_base_documents`, `knowledge_base_chunks`, `telephony_trunks`, `telephony_phone_numbers`, `api_keys`, `organization_usage_cycles`) and adding the following multi-tenant tables (all with `organization_id UUID NOT NULL REFERENCES organizations(id)` and indexed on `(organization_id, ...)`):

| Module | New Tables | Key Columns & Purpose |
|---|---|---|
| **RBAC & Audit** | `organization_members`, `audit_logs` | `role` (`SUPER_ADMIN`, `ORG_ADMIN`, `SUPERVISOR`, `AGENT`, `ANALYST`), `skills JSONB`, `sip_extension`; immutable `audit_logs(org_id, actor_id, action, resource_type, resource_id, metadata_json, ip_address, created_at)`. |
| **Human Contact Center** | `agent_states`, `agent_state_logs`, `queues`, `queue_agents`, `call_wrap_ups`, `dispositions` | Mirrors `ai-native-callcenter` patterns with `organization_id`: `status` (`LOGGED_OUT`/`NOT_READY`/`READY`/`ON_CALL`/`ACW`), queue strategy, SLA seconds, tier level, wrap-up disposition & AI-drafted notes. |
| **CRM & Ticketing** | `customers`, `tickets`, `customer_notes`, `customer_segments` | `customers(org_id, phone_e164 UNIQUE per org, name, email, language_pref, tags[], custom_fields JSONB, last_interaction_at)`; `tickets(org_id, customer_id, call_run_id, subject, status, priority, assigned_to)`; `customer_notes`. |
| **Compliance & CDR** | `dnc_numbers`, `customer_consents`, `call_detail_records` | `dnc_numbers(org_id, phone_e164, source, reason, expires_at)`; `customer_consents(org_id, phone_e164, channel, purpose, consent_given, proof_ref, recorded_at, revoked_at)`; `call_detail_records` (BTRC 6-month+ indexed CDR ledger with `retention_until`, recording S3 key, leg metrics, sentiment, summary). |
| **Knowledge Base** | `kb_faqs` | `kb_faqs(org_id, kb_id, question, answer, language, embedding vector(1536), status)` alongside Dograh's `knowledge_base_documents` & `knowledge_base_chunks`. |
| **SaaS Billing** | `subscription_plans`, `org_subscriptions`, `payment_transactions`, `invoices` | BDT/USD plan limits (included minutes, agent seats, concurrency), `bkash_agreement_id` / `sslcommerz_token`, VAT/Mushak invoice numbers, usage ledger. |

*Isolation Enforcement:* Every SQLAlchemy repository method requires `organization_id` from verified JWT/API-Key/DID context, backed by PostgreSQL Row-Level Security (RLS) policies (`SET LOCAL app.current_org_id = ...`) as defense-in-depth.

---

## 14. API Planning

Extend Dograh's FastAPI `/api/v1` router (`api/routes/`) with contract-first OpenAPI schemas (auto-generating TypeScript clients for `ui/` via `@hey-api/openapi-ts`, already configured in Dograh):

- **Auth & RBAC:** `POST /api/v1/auth/{login,register,refresh,forgot-password}`, `GET/POST/PATCH /api/v1/org/members`, `GET /api/v1/org/audit-logs`
- **AI Agents & KB:** Existing Dograh `/api/v1/workflows/*` + `/api/v1/knowledge-base/*` + new `/api/v1/knowledge-base/faqs/*` & `/api/v1/knowledge-base/faq-suggestions`
- **Telephony:** `/api/v1/telephony/trunks` (IPTSP SIP CRUD + registration status), `/api/v1/telephony/dids`, `/api/v1/telephony/softphone-credentials` (ephemeral FreeSWITCH WSS SIP credentials)
- **Live Contact Center:** `/api/v1/cc/agents/me/state`, `/api/v1/cc/queues/*`, `/api/v1/cc/calls/{id}/{hold,unhold,mute,transfer,dtmf,hangup,wrap-up}`, `/api/v1/cc/supervisor/calls/{id}/monitor` (`listen|whisper|barge`), `GET /api/v1/cc/events` (SSE stream with `Last-Event-ID` resume)
- **CRM:** `/api/v1/crm/customers/*` (incl. `GET /lookup?phone=+880...`), `/api/v1/crm/tickets/*`, `/api/v1/crm/customers/{id}/notes`
- **Campaigns & Compliance:** Existing Dograh `/api/v1/campaigns/*` + `POST /api/v1/campaigns/{id}/import-excel`, `/api/v1/compliance/dnc/*`, `/api/v1/compliance/consents/*`
- **Call Intelligence & Analytics:** `/api/v1/calls/*` (CDRs, signed S3 recording stream URL, transcript, AI summary, sentiment, QA), `/api/v1/analytics/{overview,agents,queues,campaigns}`
- **Billing & Super Admin:** `/api/v1/billing/{plans,subscription,usage,invoices}`, `/api/v1/billing/webhooks/{sslcommerz,bkash,stripe}`, `/api/v1/superadmin/{organizations,subscriptions,health,usage}`

---

## 15. Security Planning

1. **Tenant Isolation:** Mandatory `organization_id` scoping in FastAPI dependencies + PostgreSQL RLS + per-tenant MinIO/S3 prefixes (`/{org_id}/...`) + namespaced Redis keys + per-tenant FreeSWITCH dialplan contexts.
2. **Authentication & Secrets:** `bcrypt` password hashing, short-lived JWT access tokens + HttpOnly refresh cookies, SHA-256 hashed API keys, encrypted-at-rest provider & SIP trunk credentials (AES-256-GCM via KMS/app master key). **Never** log secrets or expose `.env` values.
3. **RBAC:** Enforced on every endpoint (`SUPER_ADMIN`, `ORG_ADMIN`, `SUPERVISOR`, `AGENT`, `ANALYST`); agents can only view assigned calls/customers/tickets unless granted queue scope.
4. **Telephony & Media Security:** TLS + SRTP where supported by Bangladesh IPTSPs; IP allowlisting on FreeSWITCH Sofia external profile; HMAC-signed WebSocket media tokens (`TELEPHONY_WS_TOKEN_ENFORCE=true` from Dograh); SSRF egress allowlist for AI HTTP tools (adapted from `ai-native-callcenter/internal/egress/policy.go`); rate limiting on auth & call origination.
5. **Recording & PII Protection:** AES-256 server-side encryption on MinIO/S3 recordings; short-lived presigned playback URLs (15-min expiry); PII redaction in OpenTelemetry logs/traces; immutable `audit_logs` for every recording download, export, role change, and DND update.

---

## 16. Bangladesh-Specific Considerations

### 16.1 Telephony & BTRC Compliance
- **Verified Requirements (BTRC Call Center & IPTSP Guidelines):**
  - SIP trunks and virtual hotline numbers must be procured from **BTRC-licensed IPTSPs** (routing legally through licensed ICX/IGW — unauthorized VoIP call termination/bypass is strictly illegal).
  - Organizations operating domestic/international call centers require **BTRC Call Center Registration Certificates** matching capacity and topology.
  - **Mandatory Recording & CDR Retention:** BTRC guidelines mandate retaining Call Detail Records (CDRs) and voice recordings for **a minimum of 6 months** for regulatory/law-enforcement inspection. CallPilot AI will enforce a default **180-day minimum retention lock** on CDRs and S3 recordings (configurable upward, e.g., 1–5 years for banks).
  - **Network Segregation:** Enterprise/on-prem deployments must support logical/physical segregation of SIP voice traffic from general office internet.
  - **Numbering:** Full normalization for Bangladesh `+8801[3-9]XXXXXXXX` (mobile) and `+88096XXXXXXXX` (IPTSP) numbers.

### 16.2 Language & Code-Switching (Bangla / English / Banglish)
- **Accent Localization:** Bangladeshi Bangla (`bn-BD`) differs noticeably in accent and vocabulary from West Bengal Bangla (`bn-IN`). Default TTS to **Azure `bn-BD-NabanitaNeural` / `bn-BD-PradeepNeural`** rather than `bn-IN` voices.
- **Banglish Strategy:** Support two selectable agent modes:
  1. **Cascade Mode (Cost-Optimized & Deterministic Tools):** Deepgram Nova-3 (`bn`) or Google Chirp 2 (`bn-BD`) STT → Gemini 2.5 Flash / GPT-4o-mini LLM (with explicit system prompt handling Romanized/mixed Banglish + Bengali script) → Azure `bn-BD` TTS.
  2. **Native Audio Mode (Best Banglish Fluency):** **Gemini Live API (`bn-BD`)** for seamless mid-sentence code-switching (e.g., *"Vai amar order status ta check kore den"*), with strict JSON tool-call guardrails.

### 16.3 Data Protection, Consent & DND
- **Personal Data Protection Act, 2026 (Act No. 63 of 2026):** Passed April 2026 (retroactively effective Nov 6, 2025 for core duties). Voiceprints, phone numbers, and call recordings are personal/sensitive data requiring:
  - Free, specific, informed, revocable **consent** and clear pre-call recording disclosure (*"Maner unnoyer jonno ei call ti record kora hocche"*).
  - **Data Subject Rights:** Built-in tools in CallPilot AI CRM to export, correct, or anonymize/erase customer data (subject to statutory BTRC 6-month CDR retention conflicts).
  - **Cross-Border Data Transfer Controls:** Support **Bangladesh-local deployment** (BD VPS/DC or regional cloud) and self-hosted DB/MinIO/FreeSWITCH so sensitive banking/MFS data stays in-country; document third-party AI API data-processing flows clearly for tenants.
- **DND Enforcement:** Hard pre-dial check against `dnc_numbers` + automated voice opt-out capture + configurable Bangladesh outbound calling window (e.g., 09:00–20:00 `Asia/Dhaka`).

> **LEGAL VERIFICATION REQUIRED:** Before commercial launch in Bangladesh, legal counsel must formally verify: (1) SaaS platform liability vs. tenant BTRC Call Center Registration responsibility, (2) cross-border voice audio transmission to foreign LLM/STT/TTS APIs under PDPA 2026 Section rules for banks/MFS (Bangladesh Bank ICT guidelines may require on-prem/local models for Tier-1 banks), (3) exact BTRC DND registry API/feed integration procedures with MNOs/IPTSPs, and (4) VAT/Mushak-6.3 digital invoicing compliance.

---

## 17. Development Roadmap

**Team & Estimation Assumptions:** Estimates assume **1–2 full-stack/AI engineers** (1 Senior Full-Stack/Backend + 1 Frontend/Telephony engineer, or 1 solo senior engineer multiplying calendar duration by ~1.7x). Sprints are 2 weeks.

| Phase | Duration (2-Dev / Solo) | Complexity | Primary Source Repo | Core Tasks | Key Deliverables & Acceptance Criteria |
|---|---|---|---|---|---|
| **Phase 1: Foundation** | 2 wks / 3.5 wks | Medium | `dograh-main` (base) + `ai-native-callcenter` (RBAC/Audit) | Fork/bootstrap `dograh-main`; remove MPS hard dependencies; add 5-role RBAC (`organization_members`), `audit_logs`, PG RLS; rebrand UI shell & auth/onboarding flows. | Local stack runs via `dev.py`; multi-tenant login/org isolation passes pytest; RBAC & audit logs verified; zero MPS calls required for core boot. |
| **Phase 2: Voice Infrastructure & BD Telephony** | 3 wks / 5 wks | High | `dograh-main` + `pipecat-main` + `ai-native-callcenter/freeswitch` | Containerize FreeSWITCH edge with multi-tenant IPTSP SIP trunks & DIDs; build `freeswitch_esl` adapter in FastAPI; bridge FreeSWITCH ↔ Pipecat; configure & benchmark Bangla/Banglish pipelines (Deepgram Nova-3, Azure `bn-BD`, Gemini Live); add mandatory recording disclosure. | Inbound & outbound PSTN calls work over a real BD IPTSP SIP trunk; Bangla & Banglish AI conversation achieves <1.2s median E2E latency with clean barge-in; recordings save to MinIO. |
| **Phase 3: Human Contact Center** | 3 wks / 5 wks | High | `ai-native-callcenter` (patterns) + `SIP.js` | Implement `agent_states`, `queues`, `queue_agents`, `call_wrap_ups`; integrate FreeSWITCH `mod_callcenter` via ESL; embed `SIP.js` WebRTC softphone over FreeSWITCH WSS + Coturn; build Live Agent Desktop (Hold/Mute/Transfer/ACW), AI-to-human handoff with transcript screen-pop, and Supervisor Monitor (Listen/Whisper/Barge). | AI transfers live call to queued human agent in <2s; agent answers in browser without Chrome extension; screen-pop displays AI transcript + customer info; supervisor can Listen/Whisper/Barge. |
| **Phase 4: CRM, Knowledge Base & Campaigns** | 3 wks / 5 wks | Medium-High | `dograh-main` (KB/Campaigns) + `Aiva-main` (Memory/FAQ) + **BUILD** (CRM) | Build multi-tenant CRM (`customers`, `tickets`, `customer_notes`, screen-pop, returning-caller memory); replace MPS KB parser with local `pymupdf`/`python-docx` + add `kb_faqs` & FAQ-gap suggestions; add `.xlsx` campaign import, `dnc_numbers`, `customer_consents`, and BD calling-hour enforcement. | Upload PDF/DOCX & FAQs -> AI answers grounded questions via `pgvector`; upload 1,000-row Excel campaign -> DND/non-consented numbers skipped automatically; CRM ticket created from live call. |
| **Phase 5: Call Intelligence & Analytics** | 2 wks / 3 wks | Medium | `dograh-main` (QA/Reports) + `Aiva-main/lib/insights.ts` | Enhance post-call ARQ pipeline for Bangla/English/Banglish summaries, sentiment, call outcomes, action items, and BTRC 6-month CDR retention; build Call History player (waveform + synced transcript) and Analytics dashboards (AI resolution rate, AHT, agent/campaign KPIs) + CSV/CDR export. | Every completed call automatically produces recording playback, transcript, summary, sentiment, and outcome within 60s; CDR export matches BTRC fields. |
| **Phase 6: SaaS Billing & Super Admin** | 2 wks / 3.5 wks | Medium | `dograh-main` (Usage/SuperAdmin) + **BUILD** (BD Billing) | Replace `mps_billing.py` with native subscription plans, minute/seat metering, VAT/Mushak invoice generation, **SSLCommerz** + **bKash Tokenized Checkout** (+ Stripe) webhooks; enhance Super Admin console (org provisioning, plan overrides, platform usage, system health). | Org subscribes in BDT via SSLCommerz/bKash sandbox; recurring renewal & quota enforcement work end-to-end; Super Admin can suspend/inspect orgs. |
| **Phase 7: Production Readiness** | 2 wks / 3 wks | Medium-High | `dograh-main/deploy/` | Security audit (OWASP, SIP firewall, RLS penetration test); load test (50–100 concurrent SIP+AI calls); Prometheus/Grafana/Sentry alerts; automated PG/MinIO backups & restore drill; production Docker Compose & Helm deployment in BD/Singapore region. | Zero critical CVEs; 50+ concurrent calls pass stability & latency SLOs; backup/restore verified; production monitoring live. |

**Total Estimated Timeline to Production MVP:** **~17 weeks (~4 months) for a 2-developer team**, or **~28 weeks (~6.5 months) for a solo senior developer**.

---

## 18. Repository Integration Strategy & Exact Files to Reuse

### Primary Foundation
Initialize the CallPilot AI monorepo from **`dograh-main`** (`api/`, `ui/`, `pipecat/`, `deploy/`, `scripts/`, `docker-compose*.yaml`).

### Exact Modules to Extract / Integrate

| Source Repo | Exact Directories / Files | Integration Target in CallPilot AI | Conflict Resolution / Action |
|---|---|---|---|
| `dograh-main` | `api/services/pipecat/`, `api/services/workflow/`, `api/services/campaign/`, `api/services/call_concurrency/`, `api/services/telephony/`, `api/db/`, `ui/src/` | Root monorepo (`api/`, `ui/`) | Replace `api/tasks/knowledge_base_processing.py` (MPS) with local `pymupdf`/`python-docx`; replace `api/services/mps_billing.py` with native billing. |
| `pipecat-main` | `src/pipecat/transports/sip/`, `src/pipecat/extensions/{voicemail,ivr}/`, `src/pipecat/services/{deepgram,azure,google,elevenlabs}/` | `pipecat/` submodule (upgrade/sync to v1.17.0+) | Reconcile any custom Dograh patches in `dograh-main/pipecat` against upstream `pipecat-main` v1.17.0 before pinning. |
| `ai-native-callcenter-main` | `freeswitch/Dockerfile`, `freeswitch/conf/`, `freeswitch/scripts/aicc_*.lua` | New top-level `telephony/freeswitch/` container | Parameterize hardcoded single-tenant domains/queues to accept `org_{id}` variables from FastAPI ESL/XML curl. |
| `ai-native-callcenter-main` | `internal/store/migrations/{00002_telephony,00005_call_ledger,00010_after_call_work,00036_do_not_call_numbers}.sql`, `internal/agents/state.go`, `web/src/lib/xlsx.ts` | Port schemas to `api/alembic/versions/`; port state machine to `api/services/contact_center/`; reuse `xlsx.ts` logic in `ui/src/lib/` | Add `organization_id` to every ported table; do NOT import Go code into Python. |
| `Aiva-main` | `lib/callerMemory.ts`, `lib/insights.ts`, `lib/faqSuggest.ts`, `lib/slots.ts` | Port TypeScript logic into Python services under `api/services/crm/memory.py`, `api/services/intelligence/insights.py`, `api/services/kb/faq_suggest.py` | MIT-licensed; straightforward port to Python/Pydantic structured outputs. |

### New Dependencies to Install
- **Backend (`api/pyproject.toml`):** `pymupdf` (PDF parsing), `python-docx` (DOCX parsing), `openpyxl` (server-side Excel validation), `greenswitch` or `aioesl` (async FreeSWITCH ESL client), `phonenumbers` (E.164 `+880` validation), `sslcommerz-lib` / `httpx` (SSLCommerz & bKash REST APIs).
- **Frontend (`ui/package.json`):** `sip.js` (embedded WebRTC browser softphone), `read-excel-file` (client-side `.xlsx` preview/import).
- **Version Conflicts to Watch:** Dograh requires **Python `>=3.13,<3.14`** and **Node `24.x`** (`.nvmrc`); verify all Pipecat v1.17 extras and `pymupdf` wheels support Python 3.13 (all verified compatible in 2026). Do NOT pull `Aiva-main`'s mismatched React 19/18 `package.json`.

---

## 19. Execution Commands & Local Environment Setup

Verified directly from `dograh-main/scripts/dev.py`, `dograh-main/docker-compose-local.yaml`, and `ai-native-callcenter-main/Makefile`:

```bash
# 1. Foundation Setup (Dograh base — requires Python 3.13, uv, Node 24, Docker)
uv run scripts/dev.py setup
# Generates api/.env and ui/.env, installs Python venv + Pipecat extras + UI npm deps

# 2. Start Core Backing Services & Application (Postgres 17+pgvector, Redis 7, MinIO, FastAPI, ARQ, Campaign Orchestrator, Next.js)
uv run scripts/dev.py up

# 3. Run Database Migrations (Alembic)
cd api && alembic upgrade head

# 4. Start FreeSWITCH Telephony Edge (once telephony/freeswitch/ is integrated into docker-compose-local.yaml)
docker compose -f docker-compose-local.yaml --profile telephony up -d freeswitch coturn

# 5. Run Test Suites (verified from dograh-main)
cd api && pytest                       # Backend unit & integration tests (392+ files)
cd ui && npm test                      # Frontend Vitest suite (92+ files)
```

### Required Environment Variables (Names Only — Never Commit Secrets)
- **Core:** `DATABASE_URL`, `REDIS_URL`, `OSS_JWT_SECRET`, `AUTH_PROVIDER=local`, `PUBLIC_BASE_URL`, `CORS_ALLOWED_ORIGINS`
- **Storage:** `MINIO_ENDPOINT`, `MINIO_ACCESS_KEY`, `MINIO_SECRET_KEY`, `MINIO_BUCKET`, `ENABLE_CALL_RECORDING_UPLOAD=true`
- **Telephony Edge:** `FREESWITCH_ESL_HOST`, `FREESWITCH_ESL_PORT`, `FREESWITCH_ESL_PASSWORD`, `FREESWITCH_SIP_WSS_URL`, `TURN_HOST`, `TURN_SECRET`, `TELEPHONY_WS_TOKEN_SECRET`
- **Bangla/Global Voice AI:** `DEEPGRAM_API_KEY`, `AZURE_SPEECH_KEY`, `AZURE_SPEECH_REGION`, `GOOGLE_API_KEY` (Gemini Live / Chirp), `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `ELEVENLABS_API_KEY` (optional v3)
- **Bangladesh Billing:** `SSLCOMMERZ_STORE_ID`, `SSLCOMMERZ_STORE_PASSWD`, `SSLCOMMERZ_SANDBOX`, `BKASH_APP_KEY`, `BKASH_APP_SECRET`, `BKASH_USERNAME`, `BKASH_PASSWORD`, `BKASH_SANDBOX`

---

## 20. Testing & Deployment Strategy

- **Testing Strategy:**
  - **Unit & Integration (`pytest` + `vitest`):** Extend Dograh's 484 tests with tenant-isolation tests (asserting Org A cannot read Org B's CDRs, recordings, customers, or KB chunks), RBAC matrix tests, DND/Consent dial-blocker tests, and billing webhook signature tests.
  - **Voice & Bangla Evals:** Build a 30-call automated voice evaluation suite (10 pure Bangla, 10 Banglish, 10 English) over 8kHz G.711 audio measuring WER, tool-call accuracy, and E2E turn latency.
  - **Telephony E2E & Load Testing:** Use SIPp / `ai-native-callcenter`'s `aicc-loadgen` concepts against staging FreeSWITCH to validate 50–100 concurrent calls, warm/cold handoffs, and recording uploads.
- **Deployment Strategy:**
  - **MVP / SME Tier:** Single-region Docker Compose (or managed Kubernetes via Dograh's `deploy/helm/dograh/` chart) deployed in **Bangladesh local cloud/VPS** (for low SIP latency to BD IPTSPs & PDPA 2026 data residency) or **AWS/GCP Singapore** (if IPTSP peering permits, ~35–45ms RTT to Dhaka).
  - **Enterprise / Banking Tier:** Dedicated single-tenant VM/K8s deployment inside bank data center with containerized Azure/local STT-TTS and segregated voice VLAN.
  - **Backups:** Automated daily `pg_dump` + WAL archiving + S3 cross-bucket replication for mandatory 6-month+ CDR/recording retention.

---

## 21. Risks & Technical Challenges

| Risk | Severity | Mitigation |
|---|---|---|
| **Banglish Code-Switching ASR/TTS Quality on 8kHz PSTN** | High | Benchmark Deepgram Nova-3 (`bn`), Google Chirp 2 (`bn-BD`), Azure `bn-BD`, and Gemini Live on real BD mobile/PSTN audio in Phase 2 Week 1 before locking defaults. |
| **Bangladesh IPTSP SIP Trunk Quirks (NAT, Codecs, REFER, CLID)** | High | Use FreeSWITCH (not cloud-only webhooks) at the edge for full SIP header/codec/NAT control; test with 2+ licensed BD IPTSPs early; fall back to bridged transfer if carrier blocks `SIP REFER`. |
| **PDPA 2026 & Bangladesh Bank Data Residency for Banks/MFS** | High | Keep DB, recordings, and FreeSWITCH self-hosted in Bangladesh; engage BD legal counsel prior to banking pilots; support on-prem/containerized STT/TTS/LLM profiles. |
| **Dograh Submodule Divergence from Upstream Pipecat** | Medium | Audit `dograh-main/pipecat` diff early in Phase 1; minimize custom forks so upstream Pipecat voice improvements can be pulled cleanly. |
| **Browser WebRTC Audio Drops on Variable BD Broadband** | Medium | Deploy Coturn TURN over TLS (port 443) for corporate firewalls; enforce Opus DTX/FEC; show real-time network quality indicator in Agent Desktop. |
| **MPS Coupling in Dograh KB & Billing** | Medium | Explicitly strip/replace `knowledge_base_processing.py` and `mps_billing.py` in Phases 1, 4, and 6 so CallPilot AI has zero external vendor lock-in. |

---

## 22. Acceptance Criteria (Phase 1 & MVP Gate)

- **Phase 1 Planning Gate (Complete when approved):** Both `CALLPILOT_IMPLEMENTATION_PLAN.md` and `CALLPILOT_UI_UX_SPEC.md` reviewed and approved by stakeholder; zero source code modified.
- **MVP Release Gate (End of Phase 7):**
  1. Multi-tenant isolation verified (zero cross-tenant data leakage across DB, `pgvector`, Redis, MinIO, FreeSWITCH).
  2. Live inbound & outbound calls succeed over a licensed Bangladesh IPTSP SIP trunk with mandatory Bangla/English recording disclosure.
  3. Bangla, English, and Banglish AI conversations execute RAG + CRM tools with <1.2s median E2E latency and clean barge-in.
  4. AI-to-human handoff rings a queued agent's embedded `SIP.js` softphone with CRM screen-pop and AI transcript in <2 seconds.
  5. Outbound Excel/CSV campaigns strictly skip DND and non-consented numbers and respect `Asia/Dhaka` calling hours.
  6. 100% of completed calls archive CDRs + encrypted recordings (≥180-day retention lock) + transcripts + AI summaries/sentiment.
  7. End-to-end BDT subscription payment works via SSLCommerz and bKash Tokenized Checkout sandboxes.

---

## 23. References & Research Sources

*All external documentation verified on **2026-12-05**:*

1. **Deepgram Nova-3 Bengali (`bn`) STT Documentation:** https://developers.deepgram.com/docs/models-languages-overview
2. **Microsoft Azure AI Speech Language & Voice Support (`bn-BD-NabanitaNeural`, `bn-BD-PradeepNeural`):** https://learn.microsoft.com/en-us/azure/ai-services/speech-service/language-support
3. **Google Cloud Speech-to-Text V2 (Chirp / `bn-BD`) & Text-to-Speech:** https://cloud.google.com/speech-to-text/docs/v2-supported-languages & https://cloud.google.com/text-to-speech/docs/voices
4. **ElevenLabs Supported Languages (v2/Flash v2.5 exclusion of Bengali vs. v3/Scribe v1 support):** https://elevenlabs.io/docs/models
5. **Google Gemini Live API & OpenAI Realtime API:** https://ai.google.dev/gemini-api/docs/live & https://platform.openai.com/docs/guides/realtime
6. **LiveKit Telephony & SIP Documentation:** https://docs.livekit.io/telephony/
7. **BTRC Call Center & IPTSP Regulatory Guidelines (Bangladesh):** https://btrc.gov.bd/
8. **Bangladesh Personal Data Protection Act, 2026 (Act No. 63 of 2026):** Legal commentary & statutory summaries (requires formal Bangladesh legal counsel verification).
9. **SSLCommerz Developer Portal:** https://developer.sslcommerz.com/
10. **bKash Tokenized Checkout API Developer Portal:** https://developer.bka.sh/
11. **Audited Local Archives:** `dograh-main.zip` (v1.53.0), `pipecat-main.zip` (v1.17.0), `ai-native-callcenter-main.zip` (v0.9.4), `agents-main.zip` (v1.9.1), `Aiva-main.zip` (v0.3.0), `easycallcenter365-master.zip` (v0.0.1-SNAPSHOT).
