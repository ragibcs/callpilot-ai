# Workstream H9 Plan — Market Readiness & Final Release Readiness Sign-Off

**Status:** Awaiting User Approval  
**Target Findings:** Final consolidated verification across all hardening workstreams (H1–H8), release gate checklist (`docs/RELEASE_READINESS.md`), and honest operator go-live sign-off report.

---

## 1. Scope & Verification Plan

1. **Final Full Stack & Regression Verification:**
   - Re-verify live 12-container `--profile telephony` Compose stack health (`postgres`, `redis`, `minio`, `api`, `worker`, `campaign-orchestrator`, `esl-listener`, `freeswitch`, `coturn`, `ui`, `nginx`), `alembic heads` (single head `c9d10e1f2a3b`), and HTTP `200` on public/workspace/superadmin probes.
   - Re-run the full backend CI pytest suite (all H1–H8, Phase 1–7, DB boundary, route, and PG17/Redis integration tests) inside `callpilot-api:latest` against live PG17 (`callpilot_app` + `callpilot_pytest`) and Redis with zero failures and zero skips.
   - Re-run all 4 UI gates (`eslint`, `tsc --noEmit`, `vitest`, `npm run build`).
2. **Release Readiness Sign-Off (`docs/RELEASE_READINESS.md`) & Evidence (`docs/evidence/H9.md`):**
   - Consolidate verified evidence matrix covering Tenant Isolation (RLS), Call Control/ESL, Compliance (DND/PDPA/Calling Hours/Quota), Billing/No-MPS, FreeSWITCH/Coturn/Recording/180d CDR, EN/BN i18n/WCAG 2.1 AA, Backup/Restore Drill, and Nginx/OWASP Hardening.
   - Clearly separate **Verified Production-Ready Software Controls** from **External Operator Provisioning Prerequisites** (BD IPTSP SIP trunk carrier credentials + IP allowlist, Deepgram/Azure/Gemini keys, live SSLCommerz/bKash merchant keys, Let's Encrypt TLS certs, Coturn `external-ip`, and `npm audit` on online CI runner).
3. **Final Progress Update (`docs/PROGRESS.md`):**
   - Mark `H9` complete (`[x]`) with honest pass/blockers summary.

---

## 2. Gate Verification Command

```bash
# Re-run full UI + Backend H1-H8 + PG17/Redis verification + live stack health
npm --prefix ui run lint && ./ui/node_modules/.bin/tsc -p ui/tsconfig.json --noEmit && npm --prefix ui run test -- --run && npm --prefix ui run build
# Plus full pytest suite against PG17 callpilot_app & Redis
```

Waiting for your `approve` to execute **H9** final sign-off.
