#!/usr/bin/env python3
"""Idempotent Bangladesh demo tenant seed script for CallPilot AI.

Usage:
    python scripts/seed_callpilot_demo.py [--org-slug callpilot-bd-demo] [--reset]

Pass user credentials via CALLPILOT_DEMO_PASSWORD or --password; when omitted on
initial creation, a one-time cryptographically random password is generated and
printed once without hardcoding credentials in source control.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import secrets
import sys
import uuid
from pathlib import Path

from sqlalchemy import delete, select

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from api.db.db_client import DBClient
from api.db.models import (
    CallDetailRecordModel,
    CustomerConsentModel,
    CustomerModel,
    DNCNumberModel,
    KBFAQModel,
    OrganizationModel,
    OrganizationMemberModel,
    QueueModel,
    UserModel,
)
from api.utils.auth import hash_password


DEMO_USERS = [
    ("demo-admin@callpilot.bd", "ORG_ADMIN"),
    ("demo-supervisor@callpilot.bd", "SUPERVISOR"),
    ("demo-agent@callpilot.bd", "AGENT"),
    ("demo-analyst@callpilot.bd", "ANALYST"),
]

DEMO_CUSTOMERS = [
    {
        "raw_phone": "01711000101",
        "name": "রহিম উদ্দিন (Rahim Uddin)",
        "email": "rahim.uddin@dhaka.example",
        "language_pref": "bn-BD",
        "tags": ["mfs", "vip"],
        "consented": True,
    },
    {
        "raw_phone": "01819000202",
        "name": "নুসরাত জাহান (Nusrat Jahan)",
        "email": "nusrat.jahan@dhaka.example",
        "language_pref": "bn-BD",
        "tags": ["ecommerce", "cod"],
        "consented": True,
    },
    {
        "raw_phone": "01911000303",
        "name": "তানভীর আহমেদ (Tanvir Ahmed)",
        "email": "tanvir.ahmed@dhaka.example",
        "language_pref": "en-US",
        "tags": ["dnd"],
        "consented": False,
    },
    {
        "raw_phone": "01611000404",
        "name": "ফারহানা ইয়াসমিন (Farhana Yasmin)",
        "email": "farhana.yasmin@dhaka.example",
        "language_pref": "bn-BD",
        "tags": ["telecom"],
        "consented": True,
    },
]

DEMO_FAQS = [
    {
        "question": "বিকাশ বা নগদে পেমেন্ট আটকে গেলে কতক্ষণ লাগে?",
        "answer": "সাধারণত ১৫ মিনিটের মধ্যে স্বয়ংক্রিয়ভাবে রিফান্ড বা ভেরিফিকেশন সম্পন্ন হয়; ২৪ ঘণ্টার বেশি হলে ট্রানজেকশন আইডি সহ এজেন্টকে জানান।",
        "language": "bn-BD",
        "category": "payments",
    },
    {
        "question": "How long are recorded calls stored for BTRC compliance?",
        "answer": "All disclosed call recordings and BTRC CDR logs are retained in encrypted storage for at least 180 days.",
        "language": "en-US",
        "category": "compliance",
    },
]

DEMO_QUEUES = [
    ("General Support", "LONGEST_IDLE_AGENT", 30),
    ("MFS Dispute Desk", "SKILL_BASED", 20),
    ("VIP Bangla Desk", "ROUND_ROBIN", 15),
]


async def seed_demo_tenant(
    db: DBClient,
    *,
    org_slug: str = "callpilot-bd-demo",
    org_name: str = "Dhaka FinTech Contact Center",
    password: str | None = None,
    reset: bool = False,
) -> dict[str, object]:
    """Seed deterministic, idempotent Bangladesh demo data for a single tenant."""
    created_password = password or os.getenv("CALLPILOT_DEMO_PASSWORD") or secrets.token_urlsafe(14)
    created_users: list[str] = []

    async with db.superadmin_session() as s:
        res = await s.execute(
            select(OrganizationModel).where(OrganizationModel.provider_id == org_slug)
        )
        org = res.scalar_one_or_none()
        if org is None:
            org = OrganizationModel(
                provider_id=org_slug,
                name=org_name,
                public_uuid=str(uuid.uuid4()),
            )
            s.add(org)
            await s.flush()
        org_id = org.id

        if reset:
            for model in (
                CallDetailRecordModel,
                KBFAQModel,
                CustomerConsentModel,
                DNCNumberModel,
                CustomerModel,
                QueueModel,
            ):
                await s.execute(delete(model).where(model.organization_id == org_id))

        user_prefix = "" if org_slug == "callpilot-bd-demo" else f"{org_slug}-"
        for email_template, role in DEMO_USERS:
            email = f"{user_prefix}{email_template}"
            ures = await s.execute(select(UserModel).where(UserModel.email == email))
            user = ures.scalar_one_or_none()
            if user is None:
                user = UserModel(
                    provider_id=f"local-{uuid.uuid4().hex[:12]}",
                    email=email,
                    password_hash=hash_password(created_password),
                    selected_organization_id=org_id,
                    is_superuser=False,
                )
                s.add(user)
                await s.flush()
                created_users.append(email)

            mres = await s.execute(
                select(OrganizationMemberModel).where(
                    OrganizationMemberModel.organization_id == org_id,
                    OrganizationMemberModel.user_id == user.id,
                )
            )
            member = mres.scalar_one_or_none()
            if member is None:
                s.add(
                    OrganizationMemberModel(
                        organization_id=org_id,
                        user_id=user.id,
                        role=role,
                    )
                )

    await db.upsert_org_subscription(org_id, plan_code="starter", status="active")

    existing_queues = {q.name for q in await db.list_queues(org_id)}
    queues_added = 0
    for q_name, strategy, sla in DEMO_QUEUES:
        if q_name not in existing_queues:
            await db.create_queue(org_id, name=q_name, strategy=strategy, sla_seconds=sla)
            queues_added += 1

    for c in DEMO_CUSTOMERS:
        await db.upsert_customer(
            org_id,
            raw_phone=c["raw_phone"],
            name=c["name"],
            email=c["email"],
            language_pref=c["language_pref"],
            tags=c["tags"],
        )
        if c["consented"]:
            await db.record_customer_consent(
                org_id,
                raw_phone=c["raw_phone"],
                channel="VOICE",
                purpose="OUTBOUND_CAMPAIGN",
                consent_given=True,
                proof_ref=f"demo-optin-{c['raw_phone']}",
            )
        else:
            await db.upsert_dnc_number(
                org_id,
                raw_phone=c["raw_phone"],
                source="BTRC_DEMO",
                reason="Demo Do-Not-Disturb opt-out",
            )

    existing_faqs = {f.question for f in await db.list_faqs(org_id)}
    faqs_added = 0
    for faq in DEMO_FAQS:
        if faq["question"] not in existing_faqs:
            await db.create_faq(
                org_id,
                question=faq["question"],
                answer=faq["answer"],
                language=faq["language"],
                category=faq["category"],
            )
            faqs_added += 1

    await db.upsert_cdr(
        org_id,
        call_uuid=f"{org_slug}-cdr-001",
        direction="INBOUND",
        handler_type="AI_HANDOFF",
        caller_phone="+8801711000101",
        callee_phone="+8809612000111",
        duration_seconds=142,
        disclosure_played=True,
        sentiment="neutral",
        outcome="resolved",
        ai_summary="Caller reported bKash top-up delay (500 BDT); verified TX 8F3K29 and handed off to MFS Dispute Desk.",
        transcript_json=[
            {"speaker": "caller", "text": "বিকাশ থেকে টাকা কেটে নিয়েছে কিন্তু রিচার্জ হয়নি।"},
            {"speaker": "ai", "text": "আপনার ট্রানজেকশন আইডি বলবেন? আমি যাচাই করে দিচ্ছি।"},
        ],
    )
    await db.upsert_cdr(
        org_id,
        call_uuid=f"{org_slug}-cdr-002",
        direction="OUTBOUND",
        handler_type="AI_ONLY",
        caller_phone="+8809612000111",
        callee_phone="+8801819000202",
        duration_seconds=68,
        disclosure_played=True,
        sentiment="positive",
        outcome="confirmed",
        ai_summary="Confirmed cash-on-delivery schedule for Dhaka Gulshan order in Bangla.",
        transcript_json=[
            {"speaker": "ai", "text": "আসসালামু আলাইকুম, আপনার অর্ডার ডেলিভারির সময় নিশ্চিত করতে কল করেছি।"},
            {"speaker": "caller", "text": "জি, আগামীকাল বিকেলে পাঠাতে পারেন।"},
        ],
    )

    return {
        "organization_id": org_id,
        "org_slug": org_slug,
        "created_users": created_users,
        "generated_password": created_password if created_users and not password and not os.getenv("CALLPILOT_DEMO_PASSWORD") else None,
        "queues_added": queues_added,
        "customers_seeded": len(DEMO_CUSTOMERS),
        "faqs_added": faqs_added,
        "cdrs_seeded": 2,
    }


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Seed CallPilot AI Bangladesh demo tenant")
    parser.add_argument("--org-slug", default="callpilot-bd-demo", help="Organization provider_id slug")
    parser.add_argument("--org-name", default="Dhaka FinTech Contact Center", help="Organization display name")
    parser.add_argument("--password", default=None, help="Optional password for newly created demo accounts")
    parser.add_argument("--reset", action="store_true", help="Clear and re-seed demo tenant data cleanly")
    return parser.parse_args()


async def _main() -> int:
    args = _parse_args()
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        print("DATABASE_URL environment variable is required", file=sys.stderr)
        return 1
    client = DBClient(db_url)
    try:
        summary = await seed_demo_tenant(
            client,
            org_slug=args.org_slug,
            org_name=args.org_name,
            password=args.password,
            reset=args.reset,
        )
        print("CallPilot demo seed complete:")
        for key, value in summary.items():
            print(f"  {key}: {value}")
        return 0
    finally:
        await client.engine.dispose()


if __name__ == "__main__":
    raise SystemExit(asyncio.run(_main()))
