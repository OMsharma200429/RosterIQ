"""Application settings, loaded from environment variables (or a .env file).

Nothing secret is hard-coded here: DATABASE_URL has no default on purpose,
so the app fails loudly if it is not configured.
"""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Looks for .env in backend/ first, then in the repository root.
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str
    # Used only by the pytest suite. The database name MUST end with "_test".
    test_database_url: str | None = None
    jwt_secret: str = "CHANGE_THIS_SECRET_BEFORE_DEPLOYMENT"


@lru_cache
def get_settings() -> Settings:
    return Settings()
