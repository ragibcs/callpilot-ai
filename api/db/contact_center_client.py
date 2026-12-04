"""Tenant-scoped SQLAlchemy repository for Phase 3 Human Contact Center tables."""

from datetime import UTC, datetime
from typing import Optional

from sqlalchemy import select

from api.db.base_client import BaseDBClient
from api.db.models import (
    AgentStateModel,
    CallWrapUpModel,
    DispositionModel,
    QueueAgentModel,
    QueueModel,
)


class ContactCenterClient(BaseDBClient):
    async def upsert_agent_state(
        self,
        organization_id: int,
        user_id: int,
        *,
        status: str,
        reason: Optional[str] = None,
    ) -> AgentStateModel:
        async with self.tenant_session(organization_id) as session:
            res = await session.execute(
                select(AgentStateModel).where(
                    AgentStateModel.organization_id == organization_id,
                    AgentStateModel.user_id == user_id,
                )
            )
            row = res.scalar_one_or_none()
            if row is None:
                row = AgentStateModel(
                    organization_id=organization_id,
                    user_id=user_id,
                    status=status,
                    reason=reason,
                    updated_at=datetime.now(UTC),
                )
                session.add(row)
            else:
                row.status = status
                row.reason = reason
                row.updated_at = datetime.now(UTC)
            await session.flush()
            await session.refresh(row)
            return row

    async def list_agent_states(self, organization_id: int) -> list[AgentStateModel]:
        async with self.tenant_session(organization_id) as session:
            res = await session.execute(
                select(AgentStateModel).where(
                    AgentStateModel.organization_id == organization_id
                )
            )
            return list(res.scalars().all())

    async def create_queue(
        self,
        organization_id: int,
        *,
        name: str,
        strategy: str = "LONGEST_IDLE_AGENT",
        sla_seconds: int = 30,
    ) -> QueueModel:
        async with self.tenant_session(organization_id) as session:
            q = QueueModel(
                organization_id=organization_id,
                name=name,
                strategy=strategy,
                sla_seconds=sla_seconds,
            )
            session.add(q)
            await session.flush()
            await session.refresh(q)
            return q

    async def list_queues(self, organization_id: int) -> list[QueueModel]:
        async with self.tenant_session(organization_id) as session:
            res = await session.execute(
                select(QueueModel)
                .where(QueueModel.organization_id == organization_id)
                .order_by(QueueModel.name.asc())
            )
            return list(res.scalars().all())

    async def assign_agent_to_queue(
        self,
        organization_id: int,
        *,
        queue_id: int,
        user_id: int,
        tier_level: int = 1,
        tier_position: int = 1,
    ) -> QueueAgentModel:
        async with self.tenant_session(organization_id) as session:
            qa = QueueAgentModel(
                organization_id=organization_id,
                queue_id=queue_id,
                user_id=user_id,
                tier_level=tier_level,
                tier_position=tier_position,
            )
            session.add(qa)
            await session.flush()
            await session.refresh(qa)
            return qa

    async def create_wrap_up(
        self,
        organization_id: int,
        *,
        call_uuid: str,
        agent_user_id: Optional[int],
        disposition_code: str,
        notes: Optional[str] = None,
        ai_draft_notes: Optional[str] = None,
    ) -> CallWrapUpModel:
        async with self.tenant_session(organization_id) as session:
            wrap = CallWrapUpModel(
                organization_id=organization_id,
                call_uuid=call_uuid,
                agent_user_id=agent_user_id,
                disposition_code=disposition_code,
                notes=notes,
                ai_draft_notes=ai_draft_notes,
            )
            session.add(wrap)
            await session.flush()
            await session.refresh(wrap)
            return wrap

    async def list_dispositions(self, organization_id: int) -> list[DispositionModel]:
        async with self.tenant_session(organization_id) as session:
            res = await session.execute(
                select(DispositionModel).where(
                    DispositionModel.organization_id == organization_id,
                    DispositionModel.is_active.is_(True),
                )
            )
            return list(res.scalars().all())
