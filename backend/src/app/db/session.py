from collections.abc import AsyncIterator

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.db.base import Base


engine: AsyncEngine = create_async_engine(settings.postgres_dsn, future=True)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


async def get_session() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session


async def init_db() -> None:
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
        await _repair_jobs_result_id_constraints(connection)


async def check_postgres() -> bool:
    try:
        async with engine.connect() as connection:
            await connection.execute(text("select 1"))
        return True
    except Exception:
        return False


async def _repair_jobs_result_id_constraints(connection) -> None:
    if connection.dialect.name != "postgresql":
        return

    constraint_rows = await connection.execute(
        text(
            """
            select tc.constraint_name
            from information_schema.table_constraints as tc
            join information_schema.key_column_usage as kcu
              on tc.constraint_name = kcu.constraint_name
             and tc.table_schema = kcu.table_schema
            where tc.table_schema = current_schema()
              and tc.table_name = 'jobs'
              and tc.constraint_type = 'FOREIGN KEY'
              and kcu.column_name = 'result_id'
            """
        )
    )

    for constraint_name in constraint_rows.scalars():
        if not constraint_name.replace("_", "").isalnum():
            continue
        await connection.execute(text(f'alter table jobs drop constraint if exists "{constraint_name}"'))
