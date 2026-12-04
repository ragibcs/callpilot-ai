"""Tenant-scoped repository methods for RBAC, Audit Logs, Onboarding & Password Reset."""

from datetime import UTC, datetime, timedelta
from typing import Any, Optional

from sqlalchemy import desc, select
from sqlalchemy.orm import selectinload

from api.db.base_client import BaseDBClient
from api.db.models import (
    AuditLogModel,
    OrganizationMemberModel,
    OrganizationModel,
    PasswordResetTokenModel,
    UserModel,
)

VALID_ROLES = frozenset({"SUPER_ADMIN", "ORG_ADMIN", "SUPERVISOR", "AGENT", "ANALYST"})


class RBACClient(BaseDBClient):
    async def get_member_by_user(
        self, organization_id: int, user_id: int
    ) -> Optional[OrganizationMemberModel]:
        async with self.tenant_session(organization_id) as session:
            result = await session.execute(
                select(OrganizationMemberModel)
                .options(selectinload(OrganizationMemberModel.user))
                .where(
                    OrganizationMemberModel.organization_id == organization_id,
                    OrganizationMemberModel.user_id == user_id,
                )
            )
            return result.scalar_one_or_none()

    async def get_member_by_id(
        self, organization_id: int, member_id: int
    ) -> Optional[OrganizationMemberModel]:
        async with self.tenant_session(organization_id) as session:
            result = await session.execute(
                select(OrganizationMemberModel)
                .options(selectinload(OrganizationMemberModel.user))
                .where(
                    OrganizationMemberModel.organization_id == organization_id,
                    OrganizationMemberModel.id == member_id,
                )
            )
            return result.scalar_one_or_none()

    async def list_organization_members(
        self, organization_id: int
    ) -> list[OrganizationMemberModel]:
        async with self.tenant_session(organization_id) as session:
            result = await session.execute(
                select(OrganizationMemberModel)
                .options(selectinload(OrganizationMemberModel.user))
                .where(OrganizationMemberModel.organization_id == organization_id)
                .order_by(OrganizationMemberModel.created_at.asc())
            )
            return list(result.scalars().all())

    async def upsert_organization_member(
        self,
        organization_id: int,
        user_id: int,
        *,
        role: str = "ORG_ADMIN",
        skills: Optional[list[str]] = None,
        sip_extension: Optional[str] = None,
        is_active: bool = True,
    ) -> OrganizationMemberModel:
        if role not in VALID_ROLES:
            raise ValueError(f"Invalid role: {role}")
        async with self.tenant_session(organization_id) as session:
            result = await session.execute(
                select(OrganizationMemberModel).where(
                    OrganizationMemberModel.organization_id == organization_id,
                    OrganizationMemberModel.user_id == user_id,
                )
            )
            member = result.scalar_one_or_none()
            if member is None:
                member = OrganizationMemberModel(
                    organization_id=organization_id,
                    user_id=user_id,
                    role=role,
                    skills=skills or [],
                    sip_extension=sip_extension,
                    is_active=is_active,
                )
                session.add(member)
            else:
                member.role = role
                if skills is not None:
                    member.skills = skills
                if sip_extension is not None:
                    member.sip_extension = sip_extension
                member.is_active = is_active
            await session.flush()
            await session.refresh(member)
            return member

    async def update_organization_member(
        self,
        organization_id: int,
        member_id: int,
        *,
        role: Optional[str] = None,
        skills: Optional[list[str]] = None,
        sip_extension: Optional[str] = None,
        is_active: Optional[bool] = None,
    ) -> Optional[OrganizationMemberModel]:
        if role is not None and role not in VALID_ROLES:
            raise ValueError(f"Invalid role: {role}")
        async with self.tenant_session(organization_id) as session:
            result = await session.execute(
                select(OrganizationMemberModel)
                .options(selectinload(OrganizationMemberModel.user))
                .where(
                    OrganizationMemberModel.organization_id == organization_id,
                    OrganizationMemberModel.id == member_id,
                )
            )
            member = result.scalar_one_or_none()
            if member is None:
                return None
            if role is not None:
                member.role = role
            if skills is not None:
                member.skills = skills
            if sip_extension is not None:
                member.sip_extension = sip_extension
            if is_active is not None:
                member.is_active = is_active
            await session.flush()
            await session.refresh(member)
            return member

    async def create_audit_log(
        self,
        organization_id: int,
        *,
        action: str,
        resource_type: str,
        resource_id: Optional[str] = None,
        actor_user_id: Optional[int] = None,
        actor_role: Optional[str] = None,
        metadata_json: Optional[dict[str, Any]] = None,
        ip_address: Optional[str] = None,
    ) -> AuditLogModel:
        async with self.tenant_session(organization_id) as session:
            entry = AuditLogModel(
                organization_id=organization_id,
                actor_user_id=actor_user_id,
                actor_role=actor_role,
                action=action,
                resource_type=resource_type,
                resource_id=str(resource_id) if resource_id is not None else None,
                metadata_json=metadata_json or {},
                ip_address=ip_address,
            )
            session.add(entry)
            await session.flush()
            await session.refresh(entry)
            return entry

    async def list_audit_logs(
        self,
        organization_id: int,
        *,
        action: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[AuditLogModel]:
        async with self.tenant_session(organization_id) as session:
            stmt = (
                select(AuditLogModel)
                .options(selectinload(AuditLogModel.actor))
                .where(AuditLogModel.organization_id == organization_id)
            )
            if action:
                stmt = stmt.where(AuditLogModel.action == action)
            stmt = (
                stmt.order_by(desc(AuditLogModel.created_at))
                .limit(min(limit, 200))
                .offset(max(offset, 0))
            )
            result = await session.execute(stmt)
            return list(result.scalars().all())

    async def update_organization_onboarding(
        self,
        organization_id: int,
        *,
        name: Optional[str] = None,
        industry: Optional[str] = None,
        timezone: Optional[str] = None,
        default_language: Optional[str] = None,
        mark_completed: bool = False,
    ) -> Optional[OrganizationModel]:
        async with self.async_session() as session:
            async with session.begin():
                result = await session.execute(
                    select(OrganizationModel).where(OrganizationModel.id == organization_id)
                )
                org = result.scalar_one_or_none()
                if org is None:
                    return None
                if name is not None:
                    org.name = name
                if industry is not None:
                    org.industry = industry
                if timezone is not None:
                    org.timezone = timezone
                if default_language is not None:
                    org.default_language = default_language
                if mark_completed and org.onboarding_completed_at is None:
                    org.onboarding_completed_at = datetime.now(UTC)
                await session.flush()
                await session.refresh(org)
                return org

    async def create_password_reset_token(
        self, user_id: int, token_hash: str, ttl_minutes: int = 30
    ) -> PasswordResetTokenModel:
        async with self.async_session() as session:
            async with session.begin():
                record = PasswordResetTokenModel(
                    user_id=user_id,
                    token_hash=token_hash,
                    expires_at=datetime.now(UTC) + timedelta(minutes=ttl_minutes),
                )
                session.add(record)
                await session.flush()
                await session.refresh(record)
                return record

    async def consume_password_reset_token(
        self, token_hash: str, new_password_hash: str
    ) -> Optional[UserModel]:
        now = datetime.now(UTC)
        async with self.async_session() as session:
            async with session.begin():
                result = await session.execute(
                    select(PasswordResetTokenModel).where(
                        PasswordResetTokenModel.token_hash == token_hash,
                        PasswordResetTokenModel.used_at.is_(None),
                        PasswordResetTokenModel.expires_at > now,
                    )
                )
                token = result.scalar_one_or_none()
                if token is None:
                    return None
                user_res = await session.execute(
                    select(UserModel).where(UserModel.id == token.user_id)
                )
                user = user_res.scalar_one_or_none()
                if user is None:
                    return None
                user.password_hash = new_password_hash
                token.used_at = now
                await session.flush()
                return user
