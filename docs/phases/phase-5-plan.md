# Phase 5 Plan — Call Intelligence & Analytics

**Phase:** 5 of 7  
**Branch:** `feat/phase-5-intelligence-analytics`  
**Status:** Implementing

## Scope
1. **DB Migration `c5e05f4e5a05`:** `call_detail_records` (`organization_id NOT NULL`, indexed, `retention_until` ≥ 180 days BTRC lock, transcript/summary/sentiment/outcome/action items, PostgreSQL RLS).
2. **Backend Intelligence & BTRC Export:** `api/services/intelligence/insights.py` (MIT `Aiva-main/lib/insights.ts` port, 180-day retention lock, `Asia/Dhaka` BTRC CDR CSV export) + `api/routes/call_intelligence.py` (audited recording downloads & exports, analytics overview).
3. **Frontend UI:** Call History & Intelligence Drawer (`/calls`) and Analytics (`/analytics`).
4. **Verification:** `pytest api/tests/test_phase5_intelligence.py` + `alembic heads`.
