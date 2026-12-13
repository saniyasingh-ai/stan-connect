"""Application configuration loaded safely from environment variables (.env)."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Anchor paths to backend/ so running commands from any directory works consistently.
BACKEND_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BACKEND_DIR / ".env"
DEFAULT_DB_PATH = BACKEND_DIR / "stan_connect.db"
DEFAULT_DATABASE_URL = f"sqlite:///{DEFAULT_DB_PATH.as_posix()}"


class Settings(BaseSettings):
    """Settings for the Stan Connect backend."""

    app_name: str = "Stan Connect"
    database_url: str = DEFAULT_DATABASE_URL
    frontend_origin: str = "http://localhost:5173"
    session_cookie_name: str = "stan_session"
    csrf_cookie_name: str = "stan_csrf"
    session_ttl_hours: int = 168
    session_cookie_secure: bool = False

    # Milestone 2 placeholder (do not hardcode real keys here)
    gemini_api_key: str = ""

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
