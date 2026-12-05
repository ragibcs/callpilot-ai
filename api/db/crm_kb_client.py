"""Tenant-scoped SQLAlchemy repository for Phase 4 CRM, KB FAQs, DND & PDPA Consents."""

from datetime import UTC, datetime
from typing import Any, Optional

from sqlalchemy import desc, or_, select

from api.db.base_client import BaseDBClient
from api.db.models import (
    CustomerConsentModel,
    CustomerModel,
    CustomerNoteModel,
    DNCNumberModel,
    KBFAQModel,
    KBFaqSuggestionModel,
    TicketModel,
)
from api.utils.phone import normalize_phone_e164


class CRMKBComplianceClient(BaseDBClient):
    async def upsert_customer(
        self,
        organization_id: int,
        *,
        raw_phone: str,
        name: Optional[str] = None,
        email: Optional[str] = None,
        language_pref: str = "bn-BD",
        tags: Optional[list[str]] = None,
        custom_fields: Optional[dict[str, Any]] = None,
    ) -> CustomerModel:
        phone_e164 = normalize_phone_e164(raw_phone)
        async with self.tenant_session(organization_id) as session:
            res = await session.execute(
                select(CustomerModel).where(
                    CustomerModel.organization_id == organization_id,
                    CustomerModel.phone_e164 == phone_e164,
                )
            )
            cust = res.scalar_one_or_none()
            if cust is None:
                cust = CustomerModel(
                    organization_id=organization_id,
                    phone_e164=phone_e164,
                    name=name,
                    email=email,
                    language_pref=language_pref,
                    tags=tags or [],
                    custom_fields=custom_fields or {},
                    last_interaction_at=datetime.now(UTC),
                )
                session.add(cust)
            else:
                if name is not None:
                    cust.name = name
                if email is not None:
                    cust.email = email
                if language_pref:
                    cust.language_pref = language_pref
                if tags is not None:
                    cust.tags = tags
                if custom_fields is not None:
                    cust.custom_fields = custom_fields
                cust.last_interaction_at = datetime.now(UTC)
            await session.flush()
            await session.refresh(cust)
            return cust

    async def list_customers(
        self, organization_id: int, *, search: Optional[str] = None, limit: int = 50
    ) -> list[CustomerModel]:
        async with self.tenant_session(organization_id) as session:
            stmt = select(CustomerModel).where(
                CustomerModel.organization_id == organization_id
            )
            if search and search.strip():
                like = f"%{search.strip()}%"
                stmt = stmt.where(
                    or_(
                        CustomerModel.name.ilike(like),
                        CustomerModel.phone_e164.ilike(like),
                        CustomerModel.email.ilike(like),
                    )
                )
            stmt = stmt.order_by(desc(CustomerModel.created_at)).limit(min(limit, 200))
            res = await session.execute(stmt)
            return list(res.scalars().all())

    async def get_customer_by_phone(
        self, organization_id: int, raw_phone: str
    ) -> Optional[CustomerModel]:
        phone_e164 = normalize_phone_e164(raw_phone)
        async with self.tenant_session(organization_id) as session:
            res = await session.execute(
                select(CustomerModel).where(
                    CustomerModel.organization_id == organization_id,
                    CustomerModel.phone_e164 == phone_e164,
                )
            )
            return res.scalar_one_or_none()

    async def anonymize_customer(
        self, organization_id: int, customer_id: int
    ) -> Optional[tuple[CustomerModel, str]]:
        """PDPA right-to-erasure: scrub PII, mask phone, and add original phone to DND."""
        async with self.tenant_session(organization_id) as session:
            res = await session.execute(
                select(CustomerModel).where(
                    CustomerModel.organization_id == organization_id,
                    CustomerModel.id == customer_id,
                )
            )
            cust = res.scalar_one_or_none()
            if cust is None:
                return None
            original_phone = cust.phone_e164
            cust.name = "Anonymized"
            cust.email = None
            cust.phone_e164 = f"+880000{cust.id:07d}"
            cust.tags = ["PDPA_ANONYMIZED"]
            cust.custom_fields = {}

            dnd_res = await session.execute(
                select(DNCNumberModel).where(
                    DNCNumberModel.organization_id == organization_id,
                    DNCNumberModel.phone_e164 == original_phone,
                )
            )
            if dnd_res.scalar_one_or_none() is None:
                session.add(
                    DNCNumberModel(
                        organization_id=organization_id,
                        phone_e164=original_phone,
                        source="PDPA_ERASURE",
                        reason="Customer requested PDPA anonymization",
                    )
                )
            await session.flush()
            await session.refresh(cust)
            return cust, original_phone

    async def list_faq_suggestions(
        self, organization_id: int, *, status: str = "pending"
    ) -> list[KBFaqSuggestionModel]:
        async with self.tenant_session(organization_id) as session:
            res = await session.execute(
                select(KBFaqSuggestionModel)
                .where(
                    KBFaqSuggestionModel.organization_id == organization_id,
                    KBFaqSuggestionModel.status == status,
                )
                .order_by(desc(KBFaqSuggestionModel.created_at))
            )
            return list(res.scalars().all())

    async def create_faq_suggestion(
        self,
        organization_id: int,
        *,
        question: str,
        suggested_answer: str,
        source_call_uuid: Optional[str] = None,
        language: str = "bn",
    ) -> KBFaqSuggestionModel:
        async with self.tenant_session(organization_id) as session:
            row = KBFaqSuggestionModel(
                organization_id=organization_id,
                question=question,
                suggested_answer=suggested_answer,
                source_call_uuid=source_call_uuid,
                language=language,
                status="pending",
            )
            session.add(row)
            await session.flush()
            await session.refresh(row)
            return row

    async def approve_faq_suggestion(
        self, organization_id: int, suggestion_id: int
    ) -> Optional[KBFAQModel]:
        async with self.tenant_session(organization_id) as session:
            res = await session.execute(
                select(KBFaqSuggestionModel).where(
                    KBFaqSuggestionModel.organization_id == organization_id,
                    KBFaqSuggestionModel.id == suggestion_id,
                )
            )
            suggestion = res.scalar_one_or_none()
            if suggestion is None:
                return None
            suggestion.status = "approved"
            faq = KBFAQModel(
                organization_id=organization_id,
                question=suggestion.question,
                answer=suggestion.suggested_answer,
                language=suggestion.language or "bn-BD",
                category="AI_SUGGESTED",
            )
            session.add(faq)
            await session.flush()
            await session.refresh(faq)
            return faq

    async def create_ticket(
        self,
        organization_id: int,
        *,
        customer_id: int,
        subject: str,
        description: Optional[str] = None,
        call_uuid: Optional[str] = None,
        priority: str = "MEDIUM",
        assigned_to_user_id: Optional[int] = None,
    ) -> TicketModel:
        async with self.tenant_session(organization_id) as session:
            t = TicketModel(
                organization_id=organization_id,
                customer_id=customer_id,
                call_uuid=call_uuid,
                subject=subject,
                description=description,
                priority=priority,
                assigned_to_user_id=assigned_to_user_id,
            )
            session.add(t)
            await session.flush()
            await session.refresh(t)
            return t

    async def list_tickets(
        self, organization_id: int, *, customer_id: Optional[int] = None, limit: int = 50
    ) -> list[TicketModel]:
        async with self.tenant_session(organization_id) as session:
            stmt = select(TicketModel).where(TicketModel.organization_id == organization_id)
            if customer_id is not None:
                stmt = stmt.where(TicketModel.customer_id == customer_id)
            stmt = stmt.order_by(desc(TicketModel.created_at)).limit(min(limit, 200))
            res = await session.execute(stmt)
            return list(res.scalars().all())

    async def add_customer_note(
        self,
        organization_id: int,
        *,
        customer_id: int,
        author_user_id: Optional[int],
        body: str,
    ) -> CustomerNoteModel:
        async with self.tenant_session(organization_id) as session:
            note = CustomerNoteModel(
                organization_id=organization_id,
                customer_id=customer_id,
                author_user_id=author_user_id,
                body=body,
            )
            session.add(note)
            await session.flush()
            await session.refresh(note)
            return note

    async def create_faq(
        self,
        organization_id: int,
        *,
        question: str,
        answer: str,
        language: str = "bn-BD",
        category: Optional[str] = None,
    ) -> KBFAQModel:
        async with self.tenant_session(organization_id) as session:
            faq = KBFAQModel(
                organization_id=organization_id,
                question=question,
                answer=answer,
                language=language,
                category=category,
            )
            session.add(faq)
            await session.flush()
            await session.refresh(faq)
            return faq

    async def list_faqs(self, organization_id: int) -> list[KBFAQModel]:
        async with self.tenant_session(organization_id) as session:
            res = await session.execute(
                select(KBFAQModel)
                .where(KBFAQModel.organization_id == organization_id)
                .order_by(desc(KBFAQModel.created_at))
            )
            return list(res.scalars().all())

    async def upsert_dnc_number(
        self,
        organization_id: int,
        *,
        raw_phone: str,
        source: str = "MANUAL",
        reason: Optional[str] = None,
    ) -> DNCNumberModel:
        phone_e164 = normalize_phone_e164(raw_phone)
        async with self.tenant_session(organization_id) as session:
            res = await session.execute(
                select(DNCNumberModel).where(
                    DNCNumberModel.organization_id == organization_id,
                    DNCNumberModel.phone_e164 == phone_e164,
                )
            )
            row = res.scalar_one_or_none()
            if row is None:
                row = DNCNumberModel(
                    organization_id=organization_id,
                    phone_e164=phone_e164,
                    source=source,
                    reason=reason,
                )
                session.add(row)
            else:
                row.source = source
                row.reason = reason
            await session.flush()
            await session.refresh(row)
            return row

    async def get_active_dnd_set(self, organization_id: int) -> set[str]:
        now = datetime.now(UTC)
        async with self.tenant_session(organization_id) as session:
            res = await session.execute(
                select(DNCNumberModel.phone_e164).where(
                    DNCNumberModel.organization_id == organization_id,
                    or_(DNCNumberModel.expires_at.is_(None), DNCNumberModel.expires_at > now),
                )
            )
            return set(res.scalars().all())

    async def record_customer_consent(
        self,
        organization_id: int,
        *,
        raw_phone: str,
        channel: str = "VOICE",
        purpose: str = "OUTBOUND_CAMPAIGN",
        consent_given: bool = True,
        proof_ref: Optional[str] = None,
    ) -> CustomerConsentModel:
        phone_e164 = normalize_phone_e164(raw_phone)
        async with self.tenant_session(organization_id) as session:
            row = CustomerConsentModel(
                organization_id=organization_id,
                phone_e164=phone_e164,
                channel=channel,
                purpose=purpose,
                consent_given=consent_given,
                proof_ref=proof_ref,
                revoked_at=None if consent_given else datetime.now(UTC),
            )
            session.add(row)
            await session.flush()
            await session.refresh(row)
            return row

    async def get_consented_phone_set(self, organization_id: int) -> set[str]:
        async with self.tenant_session(organization_id) as session:
            res = await session.execute(
                select(CustomerConsentModel.phone_e164).where(
                    CustomerConsentModel.organization_id == organization_id,
                    CustomerConsentModel.consent_given.is_(True),
                    CustomerConsentModel.revoked_at.is_(None),
                )
            )
            return set(res.scalars().all())
