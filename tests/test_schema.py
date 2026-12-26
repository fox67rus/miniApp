"""Schema tests after Alembic migration."""

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.asyncio
async def test_four_tables_exist_after_migration(db_session: AsyncSession) -> None:
    def _table_names(sync_session) -> set[str]:
        return set(inspect(sync_session.connection()).get_table_names())

    table_names = await db_session.run_sync(_table_names)
    assert {"users", "service_types", "service_options", "requests"} <= table_names

    columns = await db_session.execute(
        text(
            """
            SELECT table_name, column_name
            FROM information_schema.columns
            WHERE table_schema = 'public'
              AND column_name IN ('price_min', 'price_max')
            """
        )
    )
    assert columns.all() == []
