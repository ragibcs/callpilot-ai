from contextlib import asynccontextmanager
from typing import Any, AsyncIterator, Dict, List

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from api.constants import DATABASE_URL


class BaseDBClient:
    def __init__(self):
        self.engine = create_async_engine(DATABASE_URL, pool_pre_ping=True)
        self.async_session = async_sessionmaker(bind=self.engine, expire_on_commit=False)

    @asynccontextmanager
    async def tenant_session(
        self, organization_id: int, *, is_superadmin: bool = False
    ) -> AsyncIterator[AsyncSession]:
        """Open a DB session with PostgreSQL RLS tenant context bound to the transaction."""
        async with self.async_session() as session:
            async with session.begin():
                if session.bind and session.bind.dialect.name == "postgresql":
                    await session.execute(
                        text("SELECT set_config('app.current_org_id', :org_id, true)"),
                        {"org_id": str(organization_id)},
                    )
                    await session.execute(
                        text("SELECT set_config('app.is_superadmin', :is_sa, true)"),
                        {"is_sa": "true" if is_superadmin else "false"},
                    )
                yield session

    @asynccontextmanager
    async def superadmin_session(self) -> AsyncIterator[AsyncSession]:
        """Open a DB session explicitly flagged as superadmin for cross-tenant platform queries."""
        async with self.async_session() as session:
            async with session.begin():
                if session.bind and session.bind.dialect.name == "postgresql":
                    await session.execute(
                        text("SELECT set_config('app.is_superadmin', 'true', true)")
                    )
                yield session

    async def execute_raw_query(
        self, query: str, params: Dict[str, Any] = None
    ) -> List[Dict[str, Any]]:
        """
        Execute a raw SQL query and return results as a list of dictionaries.

        Args:
            query: The SQL query to execute
            params: Optional dictionary of query parameters

        Returns:
            List of dictionaries containing the query results
        """
        async with self.async_session() as session:
            result = await session.execute(text(query), params or {})
            rows = result.fetchall()
            if rows:
                # Convert rows to dictionaries
                columns = result.keys()
                return [dict(zip(columns, row)) for row in rows]
            return []
