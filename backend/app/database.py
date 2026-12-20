"""SQLite database engine, session setup, and table initialization."""

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings
from app.migrations import migrate_auth_tables, migrate_creator_profile_columns, migrate_chat_tables

# check_same_thread=False is required for SQLite when used with FastAPI.
engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False},
)


@event.listens_for(engine, "connect")
def enable_sqlite_foreign_keys(connection, _connection_record) -> None:
    """Enable SQLite foreign-key enforcement for every application connection."""
    cursor = connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy database table models."""


def init_db() -> None:
    """Import all models and create missing SQLite tables."""
    import app.models  # noqa: F401 - registers model classes with Base.metadata

    Base.metadata.create_all(bind=engine)
    migrate_auth_tables(engine)
    migrate_creator_profile_columns(engine)\n    migrate_chat_tables(engine)


def get_db():
    """Yield a database session per request and close it afterward."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
