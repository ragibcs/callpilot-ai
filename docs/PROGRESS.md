# CallPilot AI — Engineering Progress Log

**Last Updated:** 2026-12-05

## Completed
- **Phase 0 (Research & Architecture):**
  - Source-code audit of all 6 supplied archives (`dograh-main`, `pipecat-main`, `ai-native-callcenter-main`, `agents-main`, `Aiva-main`, `easycallcenter365-master`).
  - Published `docs/CALLPILOT_IMPLEMENTATION_PLAN.md` and `docs/CALLPILOT_UI_UX_SPEC.md`.
  - Installed `.agents/AGENTS.md` project rules.
  - Extracted 11 Figma/Design Canvas screens into `docs/design/`.
- **Phase 1 Pre-Implementation Audit:**
  - Verified 29/29 paths in Implementation Plan Section 18.
  - Audited `dograh-main/api` Pipecat imports (120/140 match upstream `pipecat-main` v1.17.0; 20 fork-specific modules categorized).
  - Cataloged all 30 backend + 4 frontend external MPS references in `dograh-main`.
  - Wrote `docs/phases/phase-1-plan.md`.

## In Progress
- **Phase 1: Foundation** — Awaiting user approval of `docs/phases/phase-1-plan.md` before bootstrapping monorepo and writing code.

## Blocked / Open Questions
1. **PK Type Conflict (`organizations.id`):** Dograh uses `Integer` PKs across 20+ tables, while `.agents/AGENTS.md` Rule 1 mentions `UUID`. Proposed default in `docs/phases/phase-1-plan.md` Section 3: keep `Integer` FK + Postgres RLS + add `public_uuid UUID` on `organizations`. Awaiting user confirmation.
2. **Phase 2 Upcoming Inputs (Not blocking Phase 1):** Will need a licensed Bangladesh IPTSP SIP trunk, 30 test audio samples (Bangla/Banglish/English), and provider API keys (Deepgram, Azure Speech `bn-BD`, Google Gemini) before Phase 2 benchmarks.

## Decisions Made
- **2026-12-05:** Vendor upstream `pipecat-main` v1.17.0 cleanly into `pipecat/` with minimal local compatibility shims rather than depending on `dograh-hq/pipecat.git`.
- **2026-12-05:** `easycallcenter365-master` permanently excluded due to proprietary commercial license.
