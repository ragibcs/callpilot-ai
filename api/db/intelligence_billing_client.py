"""Tenant-scoped SQLAlchemy repository for Phase 5 CDRs & Phase 6 BD Billing."""

from datetime import UTC, datetime
from typing import Any, Optional

from sqlalchemy import desc, func, select

from api.db.base_client import BaseDBClient
from api.db.models import (
    CallDetailRecordModel,
    InvoiceModel,
    OrgSubscriptionModel,
    PaymentTransactionModel,
)
from api.services.billing.bd_gateways import compute_bdt_invoice
from api.services.intelligence.insights import MIN_BTRC_RETENTION_DAYS, compute_retention_until
from api.utils.phone import normalize_phone_e164


class IntelligenceBillingClient(BaseDBClient):
    async def upsert_cdr(
        self,
        organization_id: int,
        *,
        call_uuid: str,
        direction: str,
        caller_phone: str,
        callee_phone: str,
        handler_type: str = "AI_ONLY",
        duration_seconds: int = 0,
        recording_s3_key: Optional[str] = None,
        disclosure_played: bool = True,
        retention_days: int = MIN_BTRC_RETENTION_DAYS,
        transcript_json: Optional[list[dict[str, str]]] = None,
        ai_summary: Optional[str] = None,
        sentiment: Optional[str] = None,
        outcome: Optional[str] = None,
        action_items_json: Optional[list[str]] = None,
    ) -> CallDetailRecordModel:
        caller_e164 = normalize_phone_e164(caller_phone)
        callee_e164 = normalize_phone_e164(callee_phone)
        now = datetime.now(UTC)
        retention_until = compute_retention_until(now, retention_days=retention_days)

        async with self.tenant_session(organization_id) as session:
            res = await session.execute(
                select(CallDetailRecordModel).where(
                    CallDetailRecordModel.organization_id == organization_id,
                    CallDetailRecordModel.call_uuid == call_uuid,
                )
            )
            cdr = res.scalar_one_or_none()
            if cdr is None:
                cdr = CallDetailRecordModel(
                    organization_id=organization_id,
                    call_uuid=call_uuid,
                    direction=direction,
                    handler_type=handler_type,
                    caller_e164=caller_e164,
                    callee_e164=callee_e164,
                    duration_seconds=duration_seconds,
                    recording_s3_key=recording_s3_key,
                    disclosure_played=disclosure_played,
                    retention_until=retention_until,
                    transcript_json=transcript_json or [],
                    ai_summary=ai_summary,
                    sentiment=sentiment,
                    outcome=outcome,
                    action_items_json=action_items_json or [],
                    started_at=now,
                    ended_at=now,
                )
                session.add(cdr)
            else:
                cdr.duration_seconds = duration_seconds
                if recording_s3_key is not None:
                    cdr.recording_s3_key = recording_s3_key
                if transcript_json is not None:
                    cdr.transcript_json = transcript_json
                if ai_summary is not None:
                    cdr.ai_summary = ai_summary
                if sentiment is not None:
                    cdr.sentiment = sentiment
                if outcome is not None:
                    cdr.outcome = outcome
                if action_items_json is not None:
                    cdr.action_items_json = action_items_json
                cdr.ended_at = now
            await session.flush()
            await session.refresh(cdr)
            return cdr

    async def list_cdrs(
        self, organization_id: int, *, limit: int = 50, offset: int = 0
    ) -> list[CallDetailRecordModel]:
        async with self.tenant_session(organization_id) as session:
            res = await session.execute(
                select(CallDetailRecordModel)
                .where(CallDetailRecordModel.organization_id == organization_id)
                .order_by(desc(CallDetailRecordModel.started_at))
                .limit(min(limit, 200))
                .offset(max(offset, 0))
            )
            return list(res.scalars().all())

    async def get_analytics_overview(self, organization_id: int) -> dict[str, Any]:
        async with self.tenant_session(organization_id) as session:
            total = (
                await session.execute(
                    select(func.count(CallDetailRecordModel.id)).where(
                        CallDetailRecordModel.organization_id == organization_id
                    )
                )
            ).scalar_one()
            ai_resolved = (
                await session.execute(
                    select(func.count(CallDetailRecordModel.id)).where(
                        CallDetailRecordModel.organization_id == organization_id,
                        CallDetailRecordModel.handler_type == "AI_ONLY",
                        CallDetailRecordModel.outcome == "resolved",
                    )
                )
            ).scalar_one()
            avg_dur = (
                await session.execute(
                    select(func.avg(CallDetailRecordModel.duration_seconds)).where(
                        CallDetailRecordModel.organization_id == organization_id
                    )
                )
            ).scalar_one()
            missed = (
                await session.execute(
                    select(func.count(CallDetailRecordModel.id)).where(
                        CallDetailRecordModel.organization_id == organization_id,
                        CallDetailRecordModel.outcome == "missed",
                    )
                )
            ).scalar_one()
            return {
                "organization_id": organization_id,
                "timezone": "Asia/Dhaka",
                "total_calls": int(total or 0),
                "ai_resolution_rate": round((ai_resolved / total) * 100.0, 2) if total else 0.0,
                "avg_handling_time_seconds": round(float(avg_dur or 0.0), 1),
                "missed_calls": int(missed or 0),
            }

    async def upsert_org_subscription(
        self,
        organization_id: int,
        *,
        plan_code: str,
        status: str = "active",
        gateway: Optional[str] = None,
        encrypted_agreement_id: Optional[str] = None,
    ) -> OrgSubscriptionModel:
        async with self.tenant_session(organization_id) as session:
            res = await session.execute(
                select(OrgSubscriptionModel).where(
                    OrgSubscriptionModel.organization_id == organization_id
                )
            )
            sub = res.scalar_one_or_none()
            if sub is None:
                sub = OrgSubscriptionModel(
                    organization_id=organization_id,
                    plan_code=plan_code,
                    status=status,
                    gateway=gateway,
                    encrypted_agreement_id=encrypted_agreement_id,
                )
                session.add(sub)
            else:
                sub.plan_code = plan_code
                sub.status = status
                if gateway is not None:
                    sub.gateway = gateway
                if encrypted_agreement_id is not None:
                    sub.encrypted_agreement_id = encrypted_agreement_id
                sub.updated_at = datetime.now(UTC)
            await session.flush()
            await session.refresh(sub)
            return sub

    async def record_payment_and_invoice(
        self,
        organization_id: int,
        *,
        gateway: str,
        external_tx_id: str,
        subtotal_bdt: int,
        mushak_bin: Optional[str] = None,
    ) -> tuple[PaymentTransactionModel, InvoiceModel]:
        inv_math = compute_bdt_invoice(subtotal_bdt)
        async with self.tenant_session(organization_id) as session:
            tx = PaymentTransactionModel(
                organization_id=organization_id,
                gateway=gateway,
                external_tx_id=external_tx_id,
                amount_bdt=inv_math["total_bdt"],
                vat_bdt=inv_math["vat_bdt"],
                status="VERIFIED",
            )
            inv = InvoiceModel(
                organization_id=organization_id,
                invoice_number=f"CP-{organization_id}-{external_tx_id}",
                mushak_bin=mushak_bin,
                subtotal_bdt=inv_math["subtotal_bdt"],
                vat_bdt=inv_math["vat_bdt"],
                total_bdt=inv_math["total_bdt"],
                status="PAID",
            )
            session.add(tx)
            session.add(inv)
            await session.flush()
            await session.refresh(tx)
            await session.refresh(inv)
            return tx, inv

    async def list_invoices(self, organization_id: int) -> list[InvoiceModel]:
        async with self.tenant_session(organization_id) as session:
            res = await session.execute(
                select(InvoiceModel)
                .where(InvoiceModel.organization_id == organization_id)
                .order_by(desc(InvoiceModel.issued_at))
            )
            return list(res.scalars().all())
