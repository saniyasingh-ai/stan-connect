"""Database engine, session setup, and table initialization for SQLite or PostgreSQL."""

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings
from app.migrations import migrate_auth_tables, migrate_creator_profile_columns, migrate_chat_tables

DATABASE_URL = settings.database_url
IS_SQLITE = DATABASE_URL.startswith("sqlite")

# Normalize Render's PostgreSQL URL to the installed psycopg 3 driver.
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)

engine_options = {}
if IS_SQLITE:
    engine_options["connect_args"] = {"check_same_thread": False}

engine = create_engine(DATABASE_URL, **engine_options)

if IS_SQLITE:
    @event.listens_for(engine, "connect")
    def enable_sqlite_foreign_keys(connection, _connection_record) -> None:
        """Enable SQLite foreign-key enforcement for every application connection."""
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy database models."""


def init_db() -> None:
    """Create missing tables and apply backwards-compatible schema upgrades."""
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    migrate_auth_tables(engine)
    migrate_creator_profile_columns(engine)
    migrate_chat_tables(engine)


def get_db():
    """Yield a database session per request and close it afterward."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
