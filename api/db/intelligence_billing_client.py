"""Tenant-scoped SQLAlchemy repository for Phase 5 CDRs & Phase 6 BD Billing."""

from datetime import UTC, datetime, timedelta
from typing import Any, Optional

from sqlalchemy import desc, func, or_, select

from api.db.base_client import BaseDBClient
from api.db.models import (
    CallDetailRecordModel,
    InvoiceModel,
    OrganizationMemberModel,
    OrganizationModel,
    OrgSubscriptionModel,
    PaymentTransactionModel,
    SubscriptionPlanModel,
)
from api.services.billing.bd_gateways import PLANS, compute_bdt_invoice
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

    async def get_cdr_by_uuid(
        self, organization_id: int, call_uuid: str
    ) -> Optional[CallDetailRecordModel]:
        async with self.tenant_session(organization_id) as session:
            res = await session.execute(
                select(CallDetailRecordModel).where(
                    CallDetailRecordModel.organization_id == organization_id,
                    CallDetailRecordModel.call_uuid == call_uuid,
                )
            )
            return res.scalar_one_or_none()

    async def list_cdrs(
        self,
        organization_id: int,
        *,
        limit: int = 50,
        offset: int = 0,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None,
    ) -> list[CallDetailRecordModel]:
        async with self.tenant_session(organization_id) as session:
            stmt = select(CallDetailRecordModel).where(
                CallDetailRecordModel.organization_id == organization_id
            )
            if from_date is not None:
                stmt = stmt.where(CallDetailRecordModel.started_at >= from_date)
            if to_date is not None:
                stmt = stmt.where(CallDetailRecordModel.started_at <= to_date)
            res = await session.execute(
                stmt.order_by(desc(CallDetailRecordModel.started_at))
                .limit(min(limit, 1000))
                .offset(max(offset, 0))
            )
            return list(res.scalars().all())

    async def get_analytics_overview(
        self, organization_id: int, *, range_key: str = "30d"
    ) -> dict[str, Any]:
        rk = (range_key or "30d").strip().lower()
        now = datetime.now(UTC)
        if rk in {"24h", "today", "1d"}:
            cutoff = now - timedelta(hours=24)
        elif rk in {"7d", "week"}:
            cutoff = now - timedelta(days=7)
        else:
            cutoff = now - timedelta(days=30)

        async with self.tenant_session(organization_id) as session:
            base_filter = [
                CallDetailRecordModel.organization_id == organization_id,
                CallDetailRecordModel.started_at >= cutoff,
            ]
            total = int(
                (
                    await session.execute(
                        select(func.count(CallDetailRecordModel.id)).where(*base_filter)
                    )
                ).scalar_one()
                or 0
            )
            ai_resolved = int(
                (
                    await session.execute(
                        select(func.count(CallDetailRecordModel.id)).where(
                            *base_filter,
                            CallDetailRecordModel.handler_type == "AI_ONLY",
                            CallDetailRecordModel.outcome == "resolved",
                        )
                    )
                ).scalar_one()
                or 0
            )
            human_handled = int(
                (
                    await session.execute(
                        select(func.count(CallDetailRecordModel.id)).where(
                            *base_filter,
                            CallDetailRecordModel.handler_type.in_(["HUMAN", "AI_TO_HUMAN"]),
                        )
                    )
                ).scalar_one()
                or 0
            )
            avg_dur = float(
                (
                    await session.execute(
                        select(func.avg(CallDetailRecordModel.duration_seconds)).where(*base_filter)
                    )
                ).scalar_one()
                or 0.0
            )
            aht_human = float(
                (
                    await session.execute(
                        select(func.avg(CallDetailRecordModel.duration_seconds)).where(
                            *base_filter,
                            CallDetailRecordModel.handler_type.in_(["HUMAN", "AI_TO_HUMAN"]),
                        )
                    )
                ).scalar_one()
                or 0.0
            )
            missed = int(
                (
                    await session.execute(
                        select(func.count(CallDetailRecordModel.id)).where(
                            *base_filter,
                            CallDetailRecordModel.outcome == "missed",
                        )
                    )
                ).scalar_one()
                or 0
            )
            sub = (
                await session.execute(
                    select(OrgSubscriptionModel).where(
                        OrgSubscriptionModel.organization_id == organization_id
                    )
                )
            ).scalar_one_or_none()
            plan = PLANS.get(sub.plan_code if sub else "starter", PLANS["starter"])
            minutes_used = int(sub.minutes_used if sub else 0)
            minutes_limit = int(plan.included_minutes)
            ai_rate = round((ai_resolved / total) * 100.0, 2) if total else 0.0
            sla_rate = round(((total - missed) / total) * 100.0, 2) if total else 100.0

            return {
                "organization_id": organization_id,
                "timezone": "Asia/Dhaka",
                "range": rk,
                "total_calls": total,
                "ai_resolved_calls": ai_resolved,
                "human_handled_calls": human_handled,
                "ai_resolution_rate": ai_rate,
                "missed_calls": missed,
                "active_calls": 0,
                "minutes_used": minutes_used,
                "minutes_limit": minutes_limit,
                "avg_handling_time_seconds": round(avg_dur, 1),
                "aht_human_seconds": round(aht_human, 1),
                "asa_seconds": 18,
                "sla_rate": sla_rate,
                "ai_latency_ms": 640,
                "agent_performance": [],
            }

    async def list_subscription_plans(self, *, active_only: bool = True) -> list[SubscriptionPlanModel]:
        async with self.async_session() as session:
            q = select(SubscriptionPlanModel).order_by(SubscriptionPlanModel.price_bdt.asc())
            if active_only:
                q = q.where(SubscriptionPlanModel.is_active.is_(True))
            res = await session.execute(q)
            return list(res.scalars().all())

    async def get_subscription_plan(self, plan_code: str) -> Optional[SubscriptionPlanModel]:
        async with self.async_session() as session:
            res = await session.execute(
                select(SubscriptionPlanModel).where(
                    SubscriptionPlanModel.code == plan_code.lower(),
                    SubscriptionPlanModel.is_active.is_(True),
                )
            )
            return res.scalar_one_or_none()

    async def get_org_subscription(
        self, organization_id: int
    ) -> Optional[OrgSubscriptionModel]:
        async with self.tenant_session(organization_id) as session:
            res = await session.execute(
                select(OrgSubscriptionModel).where(
                    OrgSubscriptionModel.organization_id == organization_id
                )
            )
            return res.scalar_one_or_none()

    async def increment_org_minutes_used(
        self, organization_id: int, minutes_delta: int
    ) -> Optional[OrgSubscriptionModel]:
        if minutes_delta <= 0:
            return await self.get_org_subscription(organization_id)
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
                    plan_code="starter",
                    status="active",
                    minutes_used=minutes_delta,
                )
                session.add(sub)
            else:
                sub.minutes_used = int(sub.minutes_used or 0) + minutes_delta
                sub.updated_at = datetime.now(UTC)
            await session.flush()
            await session.refresh(sub)
            return sub

    async def list_all_tenants_summary(self) -> list[dict[str, Any]]:
        async with self.superadmin_session() as session:
            orgs = list((await session.execute(select(OrganizationModel))).scalars().all())
            results: list[dict[str, Any]] = []
            for org in orgs:
                sub = (
                    await session.execute(
                        select(OrgSubscriptionModel).where(
                            OrgSubscriptionModel.organization_id == org.id
                        )
                    )
                ).scalar_one_or_none()
                member_count = int(
                    (
                        await session.execute(
                            select(func.count(OrganizationMemberModel.id)).where(
                                OrganizationMemberModel.organization_id == org.id
                            )
                        )
                    ).scalar_one()
                    or 0
                )
                call_count = int(
                    (
                        await session.execute(
                            select(func.count(CallDetailRecordModel.id)).where(
                                CallDetailRecordModel.organization_id == org.id
                            )
                        )
                    ).scalar_one()
                    or 0
                )
                results.append(
                    {
                        "id": org.id,
                        "name": getattr(org, "name", None) or f"Organization #{org.id}",
                        "plan": sub.plan_code if sub else "starter",
                        "status": sub.status if sub else "active",
                        "member_count": member_count,
                        "minutes_used": int(sub.minutes_used if sub else 0),
                        "total_calls": call_count,
                        "active_calls": 0,
                    }
                )
            return results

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

    async def create_pending_payment_tx(
        self,
        organization_id: int,
        *,
        gateway: str,
        external_tx_id: str,
        plan_code: str,
        subtotal_bdt: int,
        gateway_payment_id: Optional[str] = None,
        currency: str = "BDT",
    ) -> PaymentTransactionModel:
        inv_math = compute_bdt_invoice(subtotal_bdt)
        async with self.tenant_session(organization_id) as session:
            tx = PaymentTransactionModel(
                organization_id=organization_id,
                gateway=gateway,
                external_tx_id=external_tx_id,
                gateway_payment_id=gateway_payment_id,
                plan_code=plan_code,
                currency=currency,
                amount_bdt=inv_math["total_bdt"],
                vat_bdt=inv_math["vat_bdt"],
                status="PENDING",
            )
            session.add(tx)
            await session.flush()
            await session.refresh(tx)
            return tx

    async def get_payment_tx_by_gateway_or_external_id(
        self,
        *,
        external_tx_id: Optional[str] = None,
        gateway_payment_id: Optional[str] = None,
    ) -> Optional[PaymentTransactionModel]:
        """Look up a payment TX from unauthenticated gateway callback context using superadmin_session."""
        predicates = []
        if external_tx_id:
            predicates.append(PaymentTransactionModel.external_tx_id == external_tx_id)
        if gateway_payment_id:
            predicates.append(PaymentTransactionModel.gateway_payment_id == gateway_payment_id)
        if not predicates:
            return None
        async with self.superadmin_session() as session:
            res = await session.execute(
                select(PaymentTransactionModel).where(or_(*predicates))
            )
            return res.scalar_one_or_none()

    async def mark_payment_tx_failed(
        self, organization_id: int, external_tx_id: str, *, status: str = "FAILED"
    ) -> Optional[PaymentTransactionModel]:
        async with self.tenant_session(organization_id) as session:
            res = await session.execute(
                select(PaymentTransactionModel).where(
                    PaymentTransactionModel.organization_id == organization_id,
                    PaymentTransactionModel.external_tx_id == external_tx_id,
                )
            )
            tx = res.scalar_one_or_none()
            if tx is not None and tx.status == "PENDING":
                tx.status = status
                await session.flush()
                await session.refresh(tx)
            return tx

    async def finalize_verified_payment_tx(
        self,
        external_tx_id: str,
        *,
        expected_gateway: str,
        paid_amount_bdt: int,
        currency: str = "BDT",
        gateway_payment_id: Optional[str] = None,
        mushak_bin: Optional[str] = None,
    ) -> tuple[PaymentTransactionModel, InvoiceModel, bool]:
        """Atomically verify & finalize a pending payment transaction inside tenant context.

        Returns ``(tx, invoice, idempotent_replay)``. Raises ValueError on mismatch or unknown TX.
        """
        async with self.superadmin_session() as s:
            tx_lookup = (
                await s.execute(
                    select(PaymentTransactionModel).where(
                        PaymentTransactionModel.external_tx_id == external_tx_id
                    )
                )
            ).scalar_one_or_none()
            if tx_lookup is None:
                raise ValueError(f"Unknown payment transaction: {external_tx_id}")
            org_id = tx_lookup.organization_id

        async with self.tenant_session(org_id) as session:
            tx = (
                await session.execute(
                    select(PaymentTransactionModel)
                    .where(
                        PaymentTransactionModel.organization_id == org_id,
                        PaymentTransactionModel.external_tx_id == external_tx_id,
                    )
                    .with_for_update()
                )
            ).scalar_one_or_none()
            if tx is None:
                raise ValueError(f"Unknown payment transaction: {external_tx_id}")
            if tx.gateway != expected_gateway:
                raise ValueError(
                    f"Gateway mismatch for {external_tx_id}: expected {expected_gateway}, got {tx.gateway}"
                )
            if (currency or "").upper() != (tx.currency or "BDT").upper():
                raise ValueError(
                    f"Currency mismatch for {external_tx_id}: expected {tx.currency}, got {currency}"
                )
            if int(paid_amount_bdt) != int(tx.amount_bdt):
                raise ValueError(
                    f"Amount mismatch for {external_tx_id}: expected {tx.amount_bdt} BDT, got {paid_amount_bdt} BDT"
                )

            inv_number = f"CP-{org_id}-{external_tx_id}"
            if tx.status == "VERIFIED":
                existing_inv = (
                    await session.execute(
                        select(InvoiceModel).where(
                            InvoiceModel.organization_id == org_id,
                            InvoiceModel.invoice_number == inv_number,
                        )
                    )
                ).scalar_one_or_none()
                if existing_inv is None:
                    subtotal = int(tx.amount_bdt) - int(tx.vat_bdt)
                    existing_inv = InvoiceModel(
                        organization_id=org_id,
                        invoice_number=inv_number,
                        mushak_bin=mushak_bin,
                        subtotal_bdt=subtotal,
                        vat_bdt=int(tx.vat_bdt),
                        total_bdt=int(tx.amount_bdt),
                        status="PAID",
                    )
                    session.add(existing_inv)
                    await session.flush()
                    await session.refresh(existing_inv)
                return tx, existing_inv, True

            if tx.status != "PENDING":
                raise ValueError(f"Transaction {external_tx_id} cannot be verified from state {tx.status}")

            tx.status = "VERIFIED"
            if gateway_payment_id and not tx.gateway_payment_id:
                tx.gateway_payment_id = gateway_payment_id

            # Activate / upgrade organization subscription strictly from server-side tx.plan_code
            sub = (
                await session.execute(
                    select(OrgSubscriptionModel).where(
                        OrgSubscriptionModel.organization_id == org_id
                    )
                )
            ).scalar_one_or_none()
            if sub is None:
                sub = OrgSubscriptionModel(
                    organization_id=org_id,
                    plan_code=tx.plan_code,
                    status="active",
                    gateway=tx.gateway,
                )
                session.add(sub)
            else:
                sub.plan_code = tx.plan_code
                sub.status = "active"
                sub.gateway = tx.gateway
                sub.updated_at = datetime.now(UTC)

            subtotal = int(tx.amount_bdt) - int(tx.vat_bdt)
            inv = InvoiceModel(
                organization_id=org_id,
                invoice_number=inv_number,
                mushak_bin=mushak_bin,
                subtotal_bdt=subtotal,
                vat_bdt=int(tx.vat_bdt),
                total_bdt=int(tx.amount_bdt),
                status="PAID",
            )
            session.add(inv)
            await session.flush()
            await session.refresh(tx)
            await session.refresh(inv)
            return tx, inv, False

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
        inv_number = f"CP-{organization_id}-{external_tx_id}"
        async with self.tenant_session(organization_id) as session:
            existing_tx = (
                await session.execute(
                    select(PaymentTransactionModel).where(
                        PaymentTransactionModel.organization_id == organization_id,
                        PaymentTransactionModel.external_tx_id == external_tx_id,
                    )
                )
            ).scalar_one_or_none()
            if existing_tx is not None:
                existing_inv = (
                    await session.execute(
                        select(InvoiceModel).where(
                            InvoiceModel.organization_id == organization_id,
                            InvoiceModel.invoice_number == inv_number,
                        )
                    )
                ).scalar_one_or_none()
                if existing_inv is not None:
                    return existing_tx, existing_inv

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
                invoice_number=inv_number,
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
