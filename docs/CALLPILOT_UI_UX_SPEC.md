# CallPilot AI — Enterprise UI/UX Specification (Phase 1)

**Document Version:** 1.0  
**Date:** 2026-12-05  
**Companion Document:** `CALLPILOT_IMPLEMENTATION_PLAN.md`  
**Target Frontend Stack:** Next.js 15 (App Router), React 19, TypeScript 5, Tailwind CSS v4, Radix UI / shadcn/ui, `@xyflow/react`, Recharts, Zustand, Lucide Icons, `SIP.js` (WebRTC Softphone)  
**Status:** Planning Specification (No UI code implemented during Phase 1)

---

## 1. Product Design Vision

**CallPilot AI** is an enterprise-grade, multi-tenant AI voice calling and hybrid contact center SaaS platform built for high-stakes operations in **Bangladesh** (banks, MFS such as bKash/Nagad, telcos, e-commerce, hospitals/clinics, and SMEs) with global scalability.

The interface draws from the best operational patterns of **Linear** (crisp typography, keyboard-first speed, clean density), **Stripe Dashboard** (trustworthy financial/billing clarity), **Zendesk / Amazon Connect / Genesys Cloud** (zero-friction live call handling and screen-pop ergonomics), and **Dograh / Vapi** (intuitive AI voice agent configuration and visual flow editing).

**Core Design Goal:** A human call center agent answering 120 calls/day in Dhaka must be able to read a Bangla/English/Banglish AI handoff transcript, verify customer identity, mute/hold/transfer, and file a ticket **without ever hunting through nested menus or losing audio focus**.

---

## 2. UX Principles

1. **Zero-Friction Live Call Ergonomics:** Call controls (Answer, Mute, Hold, Transfer, Hangup, DTMF) are always pinned in a persistent, keyboard-accessible softphone dock—never buried behind route transitions.
2. **Instant Context on Handoff (No Repeat Questions):** When an AI agent escalates to a human, the agent's screen-pop immediately surfaces Customer Profile + AI Summary + Live Transcript + Sentiment before the agent says *"Assalamu Alaikum"*.
3. **Bangla & English First-Class Typography:** All transcripts, customer names, FAQs, and system prompts render crisp Bengali Unicode script (`Noto Sans Bengali` / `Hind Siliguri`) alongside Latin (`Inter`) without line-height clipping or font fallback jitter.
4. **Trust & Compliance Visibility:** Recording status (`REC`), DND opt-out badges, PDPA 2026 consent badges, and IPTSP trunk health are unmistakable visual cues—never hidden in tooltips.
5. **Progressive Disclosure:** Simple form-based AI Agent creation for SMEs; full `@xyflow/react` visual workflow canvas for enterprise/bank call flows.
6. **Resilience on Variable Broadband:** Explicit WebRTC/SSE connection health indicator (`Connected` / `Reconnecting` / `Poor Network`), optimistic UI for agent notes, and automatic SSE `Last-Event-ID` state recovery.

---

## 3. Design System

### 3.1 Color Palette (Light-First Enterprise Theme + Optional Dark Mode)
Designed for long 8-hour contact center shifts (high readability, low eye strain, WCAG AA ≥4.5:1 contrast):

| Token | Role | Hex (Light Mode) | Hex (Dark Mode) | Usage |
|---|---|---|---|---|
| `--bg-canvas` | App Background | `#F8FAFC` (Slate 50) | `#0B1120` | Main workspace background |
| `--bg-surface` | Card / Panel | `#FFFFFF` | `#111827` | Cards, drawers, modals, tables |
| `--bg-subtle` | Muted Surface | `#F1F5F9` (Slate 100) | `#1E293B` | Table headers, secondary panels |
| `--border-default` | Structural Border | `#E2E8F0` (Slate 200) | `#334155` | 1px card/table dividers |
| `--text-primary` | Primary Text | `#0F172A` (Slate 900) | `#F8FAFC` | Headings, values, transcripts |
| `--text-secondary` | Secondary Text | `#475569` (Slate 600) | `#94A3B8` | Labels, metadata, timestamps |
| `--brand-primary` | Primary Action | `#0F766E` (Teal 700) | `#14B8A6` (Teal 500) | Primary buttons, active nav, brand accent |
| `--brand-hover` | Primary Hover | `#115E59` (Teal 800) | `#2DD4BF` | Button hover states |
| `--ai-accent` | AI Intelligence | `#4F46E5` (Indigo 600) | `#818CF8` | AI badges, AI-resolved metrics, summary cards |
| `--status-ready` | Success / Ready | `#15803D` (Green 700) | `#22C55E` | Agent Ready, Connected, Positive Sentiment |
| `--status-warn` | Warning / ACW | `#B45309` (Amber 700) | `#F59E0B` | Break/ACW, Queue Wait Warning, Neutral Sentiment |
| `--status-danger` | Danger / Live REC | `#B91C1C` (Red 700) | `#EF4444` | Hangup, Missed Call, DND Blocked, Negative Sentiment |
| `--status-info` | Info / Ringing | `#0369A1` (Sky 700) | `#38BDF8` | Incoming Call, Transferring, Processing |

### 3.2 Typography
- **Latin UI Font:** `Inter` (loaded via `next/font/google`) — weights `400`, `500`, `600`, `700`.
- **Bengali Script Font:** `Hind Siliguri` or `Noto Sans Bengali` (loaded via `next/font/google`) in the CSS fallback stack (`font-sans: Inter, "Hind Siliguri", sans-serif`) with `line-height: 1.6` for Bengali transcript blocks to prevent vowel-sign (*kar*) clipping.
- **Monospace Font:** `JetBrains Mono` for phone numbers (`+880 17XX-XXXXXX`), SIP URIs, CDR IDs, API keys, and latency metrics (`tabular-nums`).
- **Type Scale:**
  - Page Title: `24px / 32px` (`text-2xl font-semibold tracking-tight`)
  - Section Heading: `18px / 26px` (`text-lg font-semibold`)
  - Card Title: `15px / 22px` (`text-[15px] font-semibold`)
  - Body / Table Cell: `14px / 20px` (`text-sm`)
  - Transcript Text (Bangla/Banglish): `14px / 24px` (`leading-relaxed`)
  - KPI Metric Figure: `28px / 34px` (`text-[28px] font-bold tabular-nums`)
  - Micro / Badge: `12px / 16px` (`text-xs font-medium`)

### 3.3 Spacing, Radius & Elevation
- **Base Unit:** `4px` grid (`4, 8, 12, 16, 20, 24, 32, 48px`).
- **Border Radius:** Cards `10px` (`rounded-xl`), Inputs/Buttons `8px` (`rounded-lg`), Badges `9999px` (`rounded-full`).
- **Shadows:** Flat 1px borders by default; subtle elevation (`shadow-sm`) on cards; `shadow-lg` reserved for incoming-call toasts, command palette (`Cmd/Ctrl+K`), and floating softphone dock.

### 3.4 Component Library & Interaction Patterns
- Built on **Radix UI + shadcn/ui** (already in `dograh-main/ui/`), extended with:
  - **Persistent Softphone Dock** (`SIP.js` WebRTC controls visible across routes during active calls)
  - **Command Palette (`Cmd/Ctrl+K`)** for rapid navigation & customer phone lookup
  - **Slide-Over Drawers** (480px–640px) for Call Detail inspection, Quick Ticket creation, and Customer editing without losing table scroll state
  - **Audio Waveform Player** with clickable timestamped transcript synchronization

---

## 4. Navigation Structure & Mermaid Navigation Diagrams

### 4.1 Primary Sidebar Navigation (240px Expanded / 64px Collapsed)

- **Workspace Switcher (Top):** Organization name + Plan badge (`Starter` / `Growth` / `Enterprise`).
- **Operations:**
  - `Dashboard` (`/dashboard`)
  - `Live Contact Center` (`/contact-center`) — with live badge count of queued calls
  - `Call History & Intelligence` (`/calls`)
- **AI & Automation:**
  - `AI Agents` (`/agents`)
  - `Knowledge Base` (`/knowledge-base`)
  - `Campaigns` (`/campaigns`)
- **Customer & Insights:**
  - `CRM` (`/crm` — Customers & Tickets)
  - `Analytics` (`/analytics`)
- **Administration:**
  - `Settings` (`/settings/{organization,users,roles,telephony,compliance,billing,integrations,audit-logs}`)
- **Platform (Super Admin Only):**
  - `Super Admin` (`/superadmin/{organizations,subscriptions,usage,health}`)

### 4.2 Application Navigation Flow

```mermaid
flowchart LR
    Auth["Auth (/login, /register, /forgot-password)"] -->|New Org| Onboard["Org Onboarding Wizard (/onboarding)"]
    Auth -->|Existing Org| RoleGate{"Role Router"}
    Onboard --> Dash["Main Dashboard (/dashboard)"]
    
    RoleGate -->|ORG_ADMIN / ANALYST| Dash
    RoleGate -->|SUPERVISOR| LiveCC["Live Contact Center (/contact-center)"]
    RoleGate -->|AGENT| LiveCC
    RoleGate -->|SUPER_ADMIN| SA["Super Admin (/superadmin)"]

    subgraph Sidebar["Persistent App Shell + Softphone Dock"]
        Dash
        LiveCC
        Agents["AI Agents (/agents -> /:id/builder)"]
        KB["Knowledge Base (/knowledge-base)"]
        Camp["Campaigns (/campaigns -> /:id)"]
        CRM["CRM (/crm/customers -> /:id, /crm/tickets)"]
        Calls["Call History (/calls -> /:id Drawer)"]
        Analytics["Analytics (/analytics)"]
        Settings["Settings (/settings/*)"]
        SA
    end

    LiveCC -->|Screen-Pop Link| CRM
    LiveCC -->|After Call| Calls
    Agents -->|Assign KB| KB
    Camp -->|Inspect Call| Calls
    CRM -->|Play Call| Calls
```

### 4.3 Live Call & Handoff Interaction Flow

```mermaid
stateDiagram-v2
    [*] --> Offline
    Offline --> Ready: Select "Ready" (Registers SIP.js WSS)
    Ready --> Break_NotReady: Select Break / Lunch / Training
    Break_NotReady --> Ready
    Ready --> IncomingRing: Inbound / AI Handoff Call Arrives
    IncomingRing --> ActiveCall: Click Answer (or Shortcut Alt+A)
    IncomingRing --> Ready: Missed (RONA -> Requeued)
    ActiveCall --> OnHold: Click Hold (Alt+H)
    OnHold --> ActiveCall: Click Resume
    ActiveCall --> TransferModal: Click Transfer (Warm / Cold)
    TransferModal --> ACW: Transfer Completed
    ActiveCall --> ACW: Caller or Agent Hangs Up
    ACW --> Ready: Submit Wrap-Up Disposition & Notes
```

---

## 5. Dashboard & App Shell Layout

- **Left Sidebar (`240px` fixed on desktop, collapsible to `64px`, slide-out drawer on tablet/mobile):** Role-filtered navigation links + quick link to `Live Contact Center`.
- **Top Header Bar (`56px` height):**
  - Left: Breadcrumb trail + Global Search / `Cmd+K` trigger (searches customers by `+880` phone, tickets, calls).
  - Right: **Agent Presence Selector** (`Ready` / `Break` / `ACW` / `Offline` — shown for `AGENT`/`SUPERVISOR`), **WebRTC Network Pill** (SIP WSS registered + RTT ms), **Notifications Bell** (escalations, campaign circuit-breaker alerts, KB finished), and **User Profile Menu** (Language switcher `EN | বাংলা`, Theme toggle, Logout).
- **Persistent Active-Call Bar (Docked Top/Bottom when agent is on a call outside `/contact-center`):** Shows caller `+880` number, duration timer, `REC` indicator, `Mute`, `Hold`, `Return to Call`, and `Hangup`.

---

## 6. Screen-by-Screen Specifications (All 11 Major Modules)

### Screen 1: Authentication & Organization Onboarding (`/login`, `/register`, `/forgot-password`, `/onboarding`)
- **Purpose:** Secure multi-tenant sign-in, password recovery, and 4-step organization setup.
- **Layout:** Split-screen (Left: CallPilot AI brand panel with Bangladesh contact center trust highlights; Right: Centered 420px card). Onboarding uses a centered 720px horizontal stepper.
- **Main Components:** Email/password form, show/hide password, "Remember me", forgot-password reset flow, and Onboarding Stepper:
  1. **Organization Profile** (Company Name, Industry: Bank/MFS/Telco/E-commerce/Hospital/SME, Timezone default `Asia/Dhaka`).
  2. **Language & AI Preset** (Default Bangla `bn-BD` / English / Banglish, Voice preview sample).
  3. **Telephony Setup** (Connect BD IPTSP SIP Trunk now or "Skip & Test via Browser WebRTC").
  4. **Invite Team** (Add initial Supervisors/Agents by email + role).
- **User Actions:** Sign in, register org, reset password, test sample voice, invite teammates, complete onboarding.
- **States:** Inline validation errors (invalid email, weak password), rate-limit alert banner, button loading spinners, expired reset-token recovery state.

### Screen 2: Main Dashboard (`/dashboard`)
- **Purpose:** Executive real-time overview of AI + human call operations and SaaS usage.
- **Layout:** 12-column responsive grid:
  - **Row 1 (6 KPI Stat Cards):** Total Calls (today/7d/30d), AI-Resolved Calls (% + count), Human-Handled Calls, Missed/Abandoned Calls, Active Calls Now (live pulsing dot), Minutes Used vs. Plan Quota (progress bar).
  - **Row 2 (8/4 split):** Left: Dual-series Area Chart (AI vs. Human Call Volume over time). Right: Live Activity Feed (active calls, recent AI handoffs, campaign alerts).
  - **Row 3 (6/6 split):** Left: Call Outcomes & Sentiment Donut Chart. Right: Recent Calls quick table (Caller, Agent/AI, Duration, Outcome, Sentiment badge, Play icon).
- **User Actions:** Switch date range (`Today`, `7D`, `30D`, `Custom`), click any KPI card to drill into `/calls` pre-filtered, click "Create AI Agent" or "Launch Campaign" quick CTAs.
- **States:** Skeleton cards/charts on load; Onboarding checklist empty state when 0 calls exist; non-blocking retry banner if analytics API fails.

### Screen 3: AI Agent Management (`/agents`, `/agents/new`, `/agents/[id]`)
- **Purpose:** Create, configure, visually design, and live-test Bangla/English/Banglish AI voice agents.
- **Layout:**
  - **List View (`/agents`):** Filter bar (Status, Language, Mode) + Card/Table grid showing Agent Name, Language pills (`বাংলা`, `EN`, `Banglish`), Voice Engine (`Cascade` vs `Gemini Live`), Assigned KB count, Total Calls, Resolution Rate, Status toggle.
  - **Agent Studio (`/agents/[id]`):** Tabbed workspace with persistent **Right-Side Live Test Panel** (Browser WebRTC mic test + real-time transcript + latency ms readout):
    - **Tab 1 — General & Voice:** Name, Persona, Language mode (`Bangla bn-BD`, `English`, `Banglish Auto`), Engine mode (Cascade STT/LLM/TTS vs. Native S2S), Voice selector (e.g., `Azure bn-BD Nabanita` / `Pradeep`) with 1-click audio preview, Interruption/Barge-in sensitivity, VAD silence timeout.
    - **Tab 2 — Instructions & Templates:** System prompt editor with Bangladesh vertical starter templates (MFS Support, Bank Card Help, E-commerce COD Confirm, Hospital Booking), mandatory recording disclosure toggle + Bangla/EN disclosure script.
    - **Tab 3 — Visual Flow Builder:** Embedded `@xyflow/react` node canvas (reused from Dograh) for multi-step flows, branching, CRM/HTTP tools, and human transfer nodes.
    - **Tab 4 — Knowledge Base & Tools:** Attach KB documents/FAQs, configure CRM lookup/ticket tools, custom HTTP/MCP tools, and Human Transfer Queue target.
    - **Tab 5 — Call Settings:** Max call duration, Voicemail/AMD behavior, Voicemail drop message, Fallback transfer number, Bound DIDs.
- **User Actions:** Create/duplicate/archive agent, switch voice/language, test live voice call in browser, publish workflow version.
- **States:** Unsaved-changes sticky bar; mic permission denied prompt in Test Panel; draft vs. published version badge.

### Screen 4: Live Contact Center (`/contact-center`)
- **Purpose:** High-efficiency real-time workspace for Human Agents and Supervisors during live calls.
- **Layout (3-Column Split — 25% / 45% / 30% on ≥1280px):**
  - **Left Panel — Queue & Agent Status:**
    - Agent Presence Switcher (`Ready`, `Break`, `Lunch`, `Training`, `ACW`, `Offline`) with state timer.
    - **Live Call Queue List:** Caller `+880` number, Customer Name (if matched), Queue Name, Wait Timer (turns amber >30s, red >60s), Handoff tag (`From AI` indigo badge vs. `Direct Inbound`).
    - *(Supervisor Tab)*: **Live Floor Monitor** — table of all active calls & online agents with 1-click `Listen`, `Whisper`, `Barge`, and `Force State` controls.
  - **Center Panel — Active Call Stage & Live Transcript:**
    - **Incoming Call Banner/Modal:** Caller info, AI Handoff reason, pulsing `Answer (Alt+A)` & `Decline` buttons.
    - **Active Call Header:** Caller name/phone, call timer, `REC` red badge, audio level meter, network quality indicator.
    - **Softphone Control Bar:** `Mute (Alt+M)`, `Hold (Alt+H)`, `Keypad (DTMF)`, `Warm/Cold Transfer`, `End Call (Alt+E)`.
    - **Live Conversation Stream:** Scrollable chat-style transcript showing prior **AI Agent ↔ Customer** messages (collapsible AI Handoff Summary card pinned at top!) plus live human-call transcription.
    - **ACW Wrap-Up Panel (slides in on call end):** AI-drafted wrap-up notes (editable), Disposition dropdown, Quick "Create Ticket" checkbox, `Complete Wrap-Up` button.
  - **Right Panel — CRM Screen-Pop & Notes:**
    - Customer Profile card (Name, Phone, Segment tags, Consent & DND badges, Language preference).
    - Tabs: `Recent Calls` (last 5 interactions), `Open Tickets` (+ inline New Ticket form), `Notes` (quick save), `KB Quick Search` (agent can search FAQs during call).
- **Responsive Behavior:** Below 1280px, Right Panel collapses into a slide-over drawer; Softphone Controls stay pinned at bottom.
- **States:** "You are Offline — Set status to Ready to receive calls" hero prompt; "Waiting for next call..." calm pulse when Ready; WebRTC disconnected red banner with 1-click Reconnect.

### Screen 5: CRM (`/crm/customers`, `/crm/customers/[id]`, `/crm/tickets`)
- **Purpose:** Manage customer profiles, interaction timelines, support tickets, notes, and segments.
- **Layout:**
  - **Customer List (`/crm/customers`):** Search by name/phone (`+880`), Segment filter pills, Consent/DND status filter, Bulk Export CSV, `+ Add Customer`. Table columns: Customer Name, Phone (mono), Segment tags, Language, Consent/DND badges, Total Calls, Open Tickets, Last Contacted.
  - **Customer Profile (`/crm/customers/[id]`):** 2-column layout. Left (320px): Identity card, inline-editable fields, Segment tags, Consent History & DND Toggle (with PDPA 2026 Export/Anonymize actions for Admins). Right: Tabbed Timeline (`All Activity`, `Call History` with inline play, `Tickets`, `Notes`).
  - **Ticket Board/List (`/crm/tickets`):** Filterable table/Kanban toggle (Status: `Open`, `In Progress`, `Waiting`, `Resolved`, `Closed`; Priority: `Urgent/High/Medium/Low`; Assigned Agent; Linked Call ID).
- **States:** Empty state with "Import Customers CSV/Excel" or "Customers are created automatically on incoming calls"; form validation for duplicate `+880` phone numbers.

### Screen 6: Campaign Management (`/campaigns`, `/campaigns/new`, `/campaigns/[id]`)
- **Purpose:** Launch, schedule, and monitor DND-compliant outbound AI calling campaigns.
- **Layout:**
  - **Campaign List (`/campaigns`):** Status filter (`Draft`, `Scheduled`, `Running`, `Paused`, `Completed`, `Circuit-Broken`), Table showing Name, AI Agent, Progress Bar (`Dialed / Total`), Connect Rate, Success/Lead Rate, Calling Window, Quick `Pause/Resume`.
  - **Create Campaign Wizard (`/campaigns/new` — 4 Steps):**
    1. **Details & Agent:** Campaign Name, AI Agent, Outbound Trunk/CLID, Calling Hours (default `09:00–20:00 Asia/Dhaka`).
    2. **Upload Contacts:** Drag-and-drop **CSV or Excel (`.xlsx`)** uploader with column-mapping preview (`phone`, `name`, custom template variables) + automatic pre-flight validation report showing: Valid Numbers, Invalid Format, **DND Excluded**, **Missing Consent Excluded**.
    3. **Dialer & Retry Rules:** Concurrency cap (up to org limit), Retry count & delay per outcome (No Answer, Busy, Voicemail), Circuit-breaker threshold.
    4. **Review & Launch:** Summary card + `Launch Now` or `Schedule`.
  - **Campaign Monitor (`/campaigns/[id]`):** Live KPI bar (Queued, Dialing, Answered, Voicemail, Failed, DND Skipped, Opt-Outs), Circuit-Breaker alert banner (if triggered), Contact-level results table with transcript/recording drawer, `Export Results CSV`.
- **States:** File parsing progress bar; explicit warning modal if attempting to dial contacts without recorded consent.

### Screen 7: Call History & Intelligence (`/calls`)
- **Purpose:** Search, audit, replay, and analyze every AI and human call.
- **Layout:**
  - **Top Filter Bar:** Search (Phone, Transcript keyword, CDR ID), Date Range, Direction (`Inbound`/`Outbound`), Handler (`AI Only`, `Human Only`, `AI -> Human`), Outcome/Disposition, Sentiment (`Positive`/`Neutral`/`Negative`), Duration range, `Export BTRC CDR CSV`.
  - **Calls Table:** Date/Time (`Asia/Dhaka`), Caller/Callee, Direction icon, Handler badge, Duration, Outcome pill, Sentiment dot, Recording Play button, Retention Lock icon (`180d+`).
  - **Call Detail Slide-Over Drawer (640px):**
    - Dual-channel **Audio Waveform Player** (playback speed `1x/1.5x/2x`, jump ±10s, Download Recording — audited!).
    - **AI Intelligence Card:** Concise Summary (in English or Bangla), Detected Sentiment + Confidence, Call Outcome/Disposition, Extracted Action Items / Structured Data, QA Score (if enabled).
    - **Synced Transcript Tab:** Speaker-labeled (`Customer`, `AI Agent`, `Human Agent`) with timestamps; clicking a line seeks the audio player.
    - **Technical / CDR Tab:** SIP Trunk, DID, Hangup Cause, E2E Latency ms, Token/Minute usage, Transfer timestamps.
- **States:** "Processing intelligence..." shimmer badge for calls ended <60s ago; "Recording unavailable (Unanswered)" muted state; presigned URL auto-refresh on audio error.

### Screen 8: Knowledge Base (`/knowledge-base`)
- **Purpose:** Manage PDF/DOCX documents and structured FAQs powering `pgvector` RAG for AI agents.
- **Layout:** Two top tabs: `Documents` and `FAQs` (+ `AI FAQ Suggestions` badge from unresolved calls).
  - **Documents Tab:** Drag-and-drop uploader (`PDF`, `DOCX`, `TXT`, max 10 MB), Table showing Filename, Size, Language, Chunk Count, Processing Status (`Queued`, `Parsing`, `Embedding`, `Ready`, `Failed` with retry), Assigned AI Agents, `Preview Chunks` drawer, Delete.
  - **FAQs Tab:** Searchable Q&A table (Question, Answer in Bangla/English, Category, Assigned Agents), inline Add/Edit modal, CSV import.
  - **FAQ Suggestions Drawer (adapted from `Aiva-main`):** Lists top recurring unanswered questions mined from recent calls with 1-click `Approve & Add to FAQ`.
- **User Actions:** Upload docs, monitor embedding progress, test semantic search query against KB, assign KB to agents.
- **States:** Upload progress indicator; failed-parse error detail (e.g., scanned image-only PDF warning).

### Screen 9: Analytics (`/analytics`)
- **Purpose:** Deep operational reporting for Org Admins, Supervisors, and Analysts.
- **Layout:** Global Date Range + Queue/Agent/Campaign filters + `Export PDF/CSV`.
  - **Section 1 — Call Volume & Containment:** Stacked Bar Chart (AI-Resolved vs. Human-Transferred vs. Abandoned) + AI Resolution Rate trend line.
  - **Section 2 — Efficiency & Latency:** Average Handling Time (AHT) for Human vs. AI, Queue Wait Time (ASA), SLA Compliance %, Average AI Response Latency (ms).
  - **Section 3 — Human Agent Performance Table:** Agent Name, Calls Handled, Avg Talk Time, Avg ACW, First-Call Resolution, QA Score, Ready vs. Break Utilization %.
  - **Section 4 — Campaign Funnel:** Uploaded → Eligible (Post-DND) → Connected → Qualified Outcome.
- **States:** Chart skeleton loaders; "Not enough data for selected range" empty state.

### Screen 10: Settings (`/settings/*`)
- **Purpose:** Organization administration, RBAC, telephony, compliance, billing, and audit logs.
- **Layout:** Secondary vertical sub-navigation (200px) + content pane:
  1. **Organization:** Logo, Name, Industry, Timezone (`Asia/Dhaka`), Default Recording Disclosure text, Retention Policy (min 180 days locked for BD compliance).
  2. **Users & Roles:** Member list, Invite user modal, Role dropdown (`Org Admin`, `Supervisor`, `Agent`, `Analyst`), Agent Skill/Queue assignment, SIP Extension auto-assignment, Deactivate user.
  3. **Telephony:** IPTSP SIP Trunks table (Provider, SIP Host, Registration Status green/red dot, Concurrent Channel Limit, Add/Edit Trunk modal), Inbound DIDs table (Phone Number `+880...`, Route Target: AI Agent or Queue).
  4. **Compliance (DND & Consent):** DND Registry table (Search/Add/Bulk Upload/Remove `+880` numbers with audit reason), PDPA 2026 Consent Logs viewer.
  5. **Billing & Usage:** Current Plan card (BDT/month), Real-time usage meters (Voice Minutes, AI Tokens, Active Seats, Storage GB), Payment Method management (**SSLCommerz** / **bKash Auto-Pay Agreement** / Card), Invoice History table with Mushak/VAT PDF download.
  6. **Integrations & API Keys:** Scoped Organization API Keys (Create once-shown key, Revoke), Outbound Webhooks (URL, Events, HMAC Secret, Delivery Logs), MCP Server endpoints.
  7. **Audit Logs:** Read-only, filterable table (Timestamp, Actor, Role, Action, Resource, IP Address, Details JSON) + CSV export.

### Screen 11: Super Admin (`/superadmin/*`)
- **Purpose:** Platform-wide governance for CallPilot AI operators (`SUPER_ADMIN` role only).
- **Layout:** Distinct top banner accent (`Super Admin Mode` slate-900 badge) to prevent accidental tenant edits:
  - **Organizations (`/superadmin/organizations`):** Searchable list of all tenants, Plan, Status (`Active`, `Trial`, `Past Due`, `Suspended`), Concurrent Calls Used, Actions: `Inspect`, `Override Limits`, `Suspend/Reactivate`, `Impersonate (Audited)`.
  - **Subscriptions & Revenue (`/superadmin/billing`):** MRR (BDT & USD), Failed Renewal Queue (bKash/SSLCommerz IPN errors), Plan Catalog editor.
  - **Platform Usage (`/superadmin/usage`):** Aggregated STT/TTS/LLM/SIP minute consumption by tenant and provider to monitor unit economics.
  - **System Health (`/superadmin/health`):** Live status cards for FastAPI API, Pipecat Voice Workers (active slots / capacity), ARQ Queue depth, FreeSWITCH ESL link + trunk count, PostgreSQL, Redis, MinIO, and Coturn.

---

## 7. Component Inventory

| Category | Reusable Components |
|---|---|
| **Layout & Shell** | `AppShell`, `SidebarNav`, `TopHeader`, `CommandPalette`, `PageHeader`, `SlideOverDrawer`, `SplitPane` |
| **Voice & Softphone** | `SoftphoneDock`, `IncomingCallModal`, `AgentStatusSelector`, `WebRtcHealthBadge`, `DtmfKeypad`, `TransferCallModal`, `SupervisorMonitorBar`, `AudioWaveformPlayer`, `SyncedTranscriptView` |
| **AI & Flow** | `VoicePreviewSelector`, `LanguageModePicker`, `WorkflowFlowCanvas` (`@xyflow/react`), `LiveAgentTestPanel`, `AiInsightCard`, `SentimentBadge` |
| **Data & Forms** | `DataTable` (sortable, paginated, filterable), `KpiStatCard`, `StatusPill`, `PhoneNumberInput` (`+880` formatter), `FileDropzone` (PDF/DOCX/CSV/XLSX), `CsvExcelColumnMapper`, `DateRangePicker` |
| **Feedback & States** | `TableSkeleton`, `ChartSkeleton`, `EmptyStateCard`, `ErrorFallbackBanner`, `ToastNotification`, `ConfirmDangerDialog` |

---

## 8. Core User Journeys

1. **Org Admin Onboarding to First AI Call (<15 min):** Register → Complete 4-step Onboarding → Upload company FAQ PDF in Knowledge Base → Create Bangla/Banglish AI Agent from template & test in Browser Test Panel → Connect BD IPTSP SIP Trunk & assign DID in Settings → Make live test call from mobile phone → Review recording, Bangla transcript & AI summary in Call History.
2. **Human Agent Handling an AI-Escalated Call:** Agent sets status to `Ready` → Incoming call rings with `From AI` badge & customer name → Agent presses `Alt+A` → Reads pinned AI Summary & Transcript immediately → Resolves customer issue, updates CRM note, creates ticket if needed → Hangs up → Reviews AI-drafted wrap-up notes, selects disposition, clicks `Complete Wrap-Up` → Returns to `Ready`.
3. **Supervisor Intervening on a Difficult Call:** Supervisor opens `Live Contact Center` → `Floor Monitor` tab → Notices an active call with `Negative Sentiment` / >8 min duration → Clicks `Listen` (silent) → Clicks `Whisper` to coach agent privately → If needed, clicks `Barge` to join conversation.
4. **Ops Manager Running a DND-Compliant Outbound Campaign:** Navigates to `Campaigns` → `+ New Campaign` → Uploads 2,000-row `.xlsx` customer list → Reviews pre-flight summary (42 DND numbers auto-excluded) → Sets `10:00–19:00 Asia/Dhaka` window & concurrency limit → Launches → Monitors live connect/outcome funnel and exports qualified leads.

---

## 9. Role-Based Interface Differences

| Route / Capability | `SUPER_ADMIN` | `ORG_ADMIN` | `SUPERVISOR` | `AGENT` | `ANALYST` |
|---|:---:|:---:|:---:|:---:|:---:|
| Main Dashboard | Org + Global | Full | Team/Queue | Personal Today | Full (Read-Only) |
| Live Contact Center (Softphone) | Optional | Full | Full + Floor Monitor | Own Queue Only | Hidden |
| Supervisor Listen/Whisper/Barge | Yes | Yes | Yes | No | No |
| AI Agents & Flow Builder | Full | Full | View Only | Hidden | View Only |
| Knowledge Base | Full | Full | Full | Search Only (in CC) | View Only |
| CRM (Customers & Tickets) | Full | Full | Full | Assigned / Screen-Pop | Read-Only |
| Campaigns & DND | Full | Full | View / Pause | Hidden | Read-Only |
| Call History & Recordings | Full | Full | Team Calls | Own Calls | Full (No Delete) |
| Analytics & Exports | Full | Full | Team + Queue | Own Stats | Full + Export |
| Settings (Billing, Telephony, RBAC, Audit) | Full | Full | Hidden | Profile Only | Hidden |
| Super Admin Console | **Full** | Hidden | Hidden | Hidden | Hidden |

---

## 10. Responsive Behavior, States & Accessibility

### 10.1 Responsive Breakpoints
- **Desktop Large (`≥1280px`):** Full 3-column Live Contact Center, expanded 240px sidebar, 6-column KPI grid.
- **Laptop (`1024px–1279px`):** Collapsible sidebar (64px default in Live CC), CRM panel toggles as slide-over drawer.
- **Tablet (`768px–1023px`):** Drawer sidebar, 2-column KPI grid, stacked cards; Live CC warns *"Desktop recommended for high-volume calling"* while keeping softphone usable.
- **Mobile (`<768px`):** Dashboard, Call History, CRM, and Analytics fully readable in single-column cards; Flow Builder & Live Contact Center show read-only status/monitor views.

### 10.2 Loading, Empty & Error States
- **Loading:** Layout-matched skeleton placeholders (never blank white screens); optimistic UI with subtle inline spinners for state toggles (`Ready`/`Break`) and notes.
- **Empty:** Actionable empty states with clear illustration/icon, 1-sentence explanation, and primary CTA (e.g., *"No AI Agents yet — Create your first Bangla/English agent in 2 minutes"*).
- **Error:** Inline field errors for forms; non-destructive retry banners for API failures; persistent top red banner if WebRTC SIP WSS or SSE disconnects with countdown auto-reconnect and manual `Reconnect Now` button.

### 10.3 Accessibility (WCAG 2.1 AA)
- Minimum `4.5:1` contrast for all body/table text and `3:1` for UI controls/status icons (never rely on color alone—pair status dots with text labels like `Ready`, `DND`, `Negative`).
- Full keyboard navigation (`Tab`, `Enter`, `Esc` to close drawers/modals, `Cmd/Ctrl+K` global search) plus dedicated Live Call hotkeys (`Alt+A` Answer, `Alt+M` Mute, `Alt+H` Hold, `Alt+E` End Call) with visible shortcut hints.
- Proper `aria-live="assertive"` announcements for incoming calls and `aria-live="polite"` for live transcript updates and queue count changes.
- Visible `2px` Teal focus rings on all interactive elements.

---

## 11. UI Implementation Recommendations & Frontend Folder Structure

Build directly on **`dograh-main/ui/`** (Next.js 15 App Router, React 19, Tailwind CSS v4, Radix/shadcn, `@xyflow/react`, `@hey-api/openapi-ts`) and add `sip.js` + `read-excel-file`:

```text
ui/src/
├── app/
│   ├── (auth)/
│   │   ├── login/page.tsx
│   │   ├── register/page.tsx
│   │   ├── forgot-password/page.tsx
│   │   └── onboarding/page.tsx
│   ├── (workspace)/
│   │   ├── layout.tsx                   # AppShell + Sidebar + TopHeader + SoftphoneProvider
│   │   ├── dashboard/page.tsx
│   │   ├── contact-center/page.tsx      # 3-Column Live Agent Desktop & Supervisor Floor
│   │   ├── agents/
│   │   │   ├── page.tsx
│   │   │   ├── new/page.tsx
│   │   │   └── [id]/page.tsx            # Tabbed Agent Studio + Flow Canvas + Test Panel
│   │   ├── crm/
│   │   │   ├── customers/page.tsx
│   │   │   ├── customers/[id]/page.tsx
│   │   │   └── tickets/page.tsx
│   │   ├── campaigns/
│   │   │   ├── page.tsx
│   │   │   ├── new/page.tsx             # 4-Step CSV/Excel Campaign Wizard
│   │   │   └── [id]/page.tsx
│   │   ├── calls/page.tsx               # Call History + Slide-Over Intelligence Drawer
│   │   ├── knowledge-base/page.tsx      # Documents + FAQs + AI FAQ Suggestions
│   │   ├── analytics/page.tsx
│   │   └── settings/
│   │       ├── organization/page.tsx
│   │       ├── users/page.tsx
│   │       ├── telephony/page.tsx
│   │       ├── compliance/page.tsx      # DND Registry + PDPA Consent Logs
│   │       ├── billing/page.tsx         # BDT Plans + SSLCommerz / bKash + Invoices
│   │       ├── integrations/page.tsx
│   │       └── audit-logs/page.tsx
│   └── (superadmin)/
│       └── superadmin/
│           ├── organizations/page.tsx
│           ├── billing/page.tsx
│           ├── usage/page.tsx
│           └── health/page.tsx
├── components/
│   ├── ui/                              # shadcn/Radix primitives (from dograh-main)
│   ├── layout/                          # AppShell, SidebarNav, TopHeader, CommandPalette
│   ├── softphone/                       # SoftphoneDock, SipProvider (SIP.js), DtmfKeypad, TransferModal
│   ├── contact-center/                  # QueueList, ActiveCallStage, SupervisorFloor, AcwWrapUpForm
│   ├── agents/                          # FlowCanvas (@xyflow/react), VoicePicker, LiveTestPanel
│   ├── calls/                           # CallDetailDrawer, AudioWaveformPlayer, SyncedTranscript
│   ├── crm/                             # CustomerScreenPop, TicketForm, ConsentBadge
│   └── campaigns/                       # ExcelCsvDropzone, DndPreflightSummary
├── hooks/
│   ├── useSipSoftphone.ts               # SIP.js WSS registration, call state, audio devices
│   ├── useRealtimeEvents.ts             # SSE client with Last-Event-ID auto-resume
│   ├── useRoleGuard.ts                  # RBAC route & action gating
│   └── useCallHotkeys.ts                # Alt+A / Alt+M / Alt+H / Alt+E bindings
├── stores/
│   ├── useAuthStore.ts                  # Current user, org, role, permissions
│   ├── useSoftphoneStore.ts             # Active call, mute/hold state, network RTT, screen-pop
│   └── useAgentPresenceStore.ts         # Ready/Break/ACW state synced with FastAPI/FreeSWITCH
└── lib/
    ├── api/                             # Auto-generated OpenAPI TS client (@hey-api/openapi-ts)
    ├── phone.ts                         # Bangladesh +880 E.164 formatting & validation
    ├── xlsx.ts                          # Adapted from ai-native-callcenter-main/web/src/lib/xlsx.ts
    └── currency.ts                      # BDT (৳) & USD ($) formatting
```

### Key Implementation Rules for Phase 2 Coding Agents
1. **Never unmount `SipProvider` during route navigation:** Mount it in `app/(workspace)/layout.tsx` so an agent navigating from `/contact-center` to `/crm/customers/[id]` never drops an active WebRTC call.
2. **Use `@hey-api/openapi-ts` codegen** from FastAPI's `/openapi.json` (matching Dograh's existing pattern) so frontend types never drift from backend schemas.
3. **Use `Intl.DateTimeFormat` with `Asia/Dhaka`** as the default tenant timezone and `৳` (`BDT`) formatting for local billing screens.
4. **Gate all Super Admin and Org Admin controls on both UI (`useRoleGuard`) and Backend FastAPI dependencies** — never rely solely on hiding sidebar links.
