# Phase 4 Plan — CRM, Knowledge Base & Campaigns

**Phase:** 4 of 7  
**Branch:** `feat/phase-4-crm-kb-campaigns`  
**Status:** Implementing

## Scope
1. **DB Migration `c4d04f3e4a04`:** `customers`, `tickets`, `customer_notes`, `kb_faqs`, `dnc_numbers`, `customer_consents` — all with `organization_id NOT NULL`, indexed, and PostgreSQL RLS.
2. **Backend Services:**
   - `api/services/crm/memory.py` (returning-caller memory ported from MIT `Aiva-main/lib/callerMemory.ts`).
   - `api/services/kb/local_parser.py` (replaces MPS parsing with local PDF/DOCX/TXT chunker) & `api/services/kb/faq_suggest.py` (MIT `Aiva-main/lib/faqSuggest.ts` port).
   - `api/services/compliance/dial_guard.py` (server-side DND + PDPA consent + `Asia/Dhaka` calling hours pre-dial guard, zero bypass flag).
   - `api/routes/crm_kb_compliance.py` (CRM, KB FAQs, DND/Consent + audit log, campaign pre-flight).
3. **Frontend UI:** CRM Customers (`/crm/customers`), Knowledge Base (`/knowledge-base`), Campaign Wizard (`/campaigns/new`).
4. **Verification:** `pytest api/tests/test_phase4_crm_kb_campaigns.py` (1,000-row campaign DND/consent skip test, local Bangla KB chunker, returning-caller memory, ticket creation, DND audit log) + `alembic heads`.
