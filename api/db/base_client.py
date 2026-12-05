from contextlib import asynccontextmanager
from contextvars import ContextVar, Token
from typing import Any, AsyncIterator, Dict, List, Optional

from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from api.constants import DATABASE_URL

_ctx_org_id: ContextVar[Optional[int]] = ContextVar("rls_org_id", default=None)
_ctx_is_superadmin: ContextVar[bool] = ContextVar("rls_is_superadmin", default=False)


def set_db_rls_context(
    organization_id: Optional[int], *, is_superadmin: bool = False
) -> tuple[Token[Optional[int]], Token[bool]]:
    """Bind tenant/superadmin RLS context to the current async execution context."""
    return (
        _ctx_org_id.set(organization_id),
        _ctx_is_superadmin.set(is_superadmin),
    )


def reset_db_rls_context(
    tokens: tuple[Token[Optional[int]], Token[bool]],
) -> None:
    """Restore previous tenant/superadmin RLS context tokens."""
    org_tok, sa_tok = tokens
    _ctx_org_id.reset(org_tok)
    _ctx_is_superadmin.reset(sa_tok)


def get_db_rls_context() -> tuple[Optional[int], bool]:
    """Return currently active (organization_id, is_superadmin) RLS context."""
    return _ctx_org_id.get(), _ctx_is_superadmin.get()


class BaseDBClient:
    def __init__(self, database_url: Optional[str] = None):
        self.engine = create_async_engine(database_url or DATABASE_URL, pool_pre_ping=True)
        self.async_session = async_sessionmaker(bind=self.engine, expire_on_commit=False)

        @event.listens_for(self.engine.sync_engine, "begin")
        def _apply_rls_on_begin(conn) -> None:
            if conn.dialect.name != "postgresql":
                return
            org_id = _ctx_org_id.get()
            is_sa = _ctx_is_superadmin.get()
            conn.execute(
                text(
                    "SELECT set_config('app.current_org_id', :org_id, true), "
                    "set_config('app.is_superadmin', :is_sa, true)"
                ),
                {
                    "org_id": str(org_id) if org_id is not None else "",
                    "is_sa": "true" if is_sa else "false",
                },
            )

    @asynccontextmanager
    async def tenant_session(
        self, organization_id: int, *, is_superadmin: bool = False
    ) -> AsyncIterator[AsyncSession]:
        """Open a DB session with PostgreSQL RLS tenant context bound to the transaction."""
        tokens = set_db_rls_context(organization_id, is_superadmin=is_superadmin)
        try:
            async with self.async_session() as session:
                tx_ctx = (
                    session.begin_nested()
                    if session.in_transaction()
                    else session.begin()
                )
                async with tx_ctx:
                    if session.bind and session.bind.dialect.name == "postgresql":
                        await session.execute(
                            text(
                                "SELECT set_config('app.current_org_id', :org_id, true), "
                                "set_config('app.is_superadmin', :is_sa, true)"
                            ),
                            {
                                "org_id": str(organization_id),
                                "is_sa": "true" if is_superadmin else "false",
                            },
                        )
                    yield session
        finally:
            reset_db_rls_context(tokens)

    @asynccontextmanager
    async def superadmin_session(self) -> AsyncIterator[AsyncSession]:
        """Open a DB session explicitly flagged as superadmin for cross-tenant platform or auth lookups."""
        tokens = set_db_rls_context(None, is_superadmin=True)
        try:
            async with self.async_session() as session:
                tx_ctx = (
                    session.begin_nested()
                    if session.in_transaction()
                    else session.begin()
                )
                async with tx_ctx:
                    if session.bind and session.bind.dialect.name == "postgresql":
                        await session.execute(
                            text(
                                "SELECT set_config('app.current_org_id', '', true), "
                                "set_config('app.is_superadmin', 'true', true)"
                            )
                        )
                    yield session
        finally:
            reset_db_rls_context(tokens)

    async def execute_raw_query(
        self, query: str, params: Dict[str, Any] = None
    ) -> List[Dict[str, Any]]:
        """
        Execute a raw SQL query and return results as a list of dictionaries.
        """
        async with self.async_session() as session:
            result = await session.execute(text(query), params or {})
            rows = result.fetchall()
            if rows:
                columns = result.keys()
                return [dict(zip(columns, row)) for row in rows]
            return []

    async def health_check(self) -> bool:
        """Run a lightweight connectivity check against the primary database."""
        await self.execute_raw_query("SELECT 1")
        return True
