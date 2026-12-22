"""Small idempotent schema upgrades compatible with SQLite and PostgreSQL."""

from sqlalchemy import Engine, inspect, text


def migrate_auth_tables(engine: Engine) -> None:
    """Create new auth tables without altering existing creator/request tables."""
    from app.models import AuthSession, User

    User.__table__.create(bind=engine, checkfirst=True)
    AuthSession.__table__.create(bind=engine, checkfirst=True)


def migrate_creator_profile_columns(engine: Engine) -> None:
    """Add optional social-link columns to existing creator tables when missing."""
    inspector = inspect(engine)
    if "creators" not in inspector.get_table_names():
        return

    existing_columns = {
        column["name"] for column in inspector.get_columns("creators")
    }
    additions = {
        "instagram_url": "VARCHAR(500)",
        "youtube_url": "VARCHAR(500)",
        "other_social_links": "JSON",
    }

    with engine.begin() as connection:
        for column_name, column_type in additions.items():
            if column_name not in existing_columns:
                connection.execute(
                    text(
                        f"ALTER TABLE creators ADD COLUMN {column_name} {column_type}"
                    )
                )

def migrate_chat_tables(engine: Engine) -> None:
    """Create the chat message table for existing installations."""
    from app.models import ChatMessage

    ChatMessage.__table__.create(bind=engine, checkfirst=True)
