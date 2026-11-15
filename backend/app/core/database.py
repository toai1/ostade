from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
import os
from app.core.config import settings

database_url = settings.DATABASE_URL

is_desktop = os.environ.get("IS_DESKTOP", "").strip().lower() in ("true", "1", "yes", "on")
if database_url.startswith("sqlite") or is_desktop:
    if not database_url.startswith("sqlite"):
        import aiosqlite
        database_url = "sqlite+aiosqlite:///./convertx.db"
    engine = create_async_engine(database_url, echo=False)
else:
    pg_url = database_url.replace("postgresql://", "postgresql+asyncpg://")
    engine = create_async_engine(pg_url, echo=True)

AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

Base = declarative_base()


USER_COLUMNS = {
    "role": "VARCHAR(20) DEFAULT 'lawyer'",
    "country": "VARCHAR(2)",
    "organization": "VARCHAR(200)",
    "firm_name": "VARCHAR(200)",
    "languages": "VARCHAR(200)",
    "years_experience": "INTEGER",
    "website": "VARCHAR(300)",
    "trial_ends_at": "DATETIME",
}

# Additive columns on tables that existed before the practice module.
CASE_EVENT_COLUMNS = {
    "matter_id": "INTEGER",
}

TRIAL_DAYS = 7


async def _add_missing_columns(conn, table: str, columns: dict):
    rows = await conn.exec_driver_sql(f"PRAGMA table_info({table})")
    existing = {row[1] for row in rows.fetchall()}
    if not existing:
        return
    for column, definition in columns.items():
        if column not in existing:
            try:
                await conn.exec_driver_sql(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
            except Exception:
                pass


async def init_db():
    # Import every model module so create_all sees the full schema even when a
    # router is imported lazily.
    import app.models.legal  # noqa: F401
    import app.models.payment  # noqa: F401
    import app.models.schedule  # noqa: F401
    import app.models.social  # noqa: F401
    import app.models.user  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        # Light-weight column migrations for databases created by older builds.
        if database_url.startswith("sqlite"):
            await _add_missing_columns(conn, "users", USER_COLUMNS)
            await _add_missing_columns(conn, "case_events", CASE_EVENT_COLUMNS)
            # Give every free member the seven-day Pro trial exactly once.
            # Once the window is written it is never reset, even after it ends.
            from datetime import datetime, timedelta

            ends = (datetime.utcnow() + timedelta(days=TRIAL_DAYS)).strftime("%Y-%m-%d %H:%M:%S.%f")
            try:
                await conn.exec_driver_sql(
                    "UPDATE users SET trial_ends_at = ? "
                    "WHERE trial_ends_at IS NULL AND LOWER(COALESCE(plan, 'free')) = 'free'",
                    (ends,),
                )
            except Exception:
                pass


async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
