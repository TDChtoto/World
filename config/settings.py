from __future__ import annotations

from dataclasses import dataclass
import os

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    """Application settings loaded from environment variables."""

    bot_token: str
    database_path: str = "makondo_search.sqlite3"
    log_level: str = "INFO"


def load_settings() -> Settings:
    """Load settings from .env and process environment."""
    load_dotenv()
    bot_token = os.getenv("BOT_TOKEN", "").strip()
    if not bot_token:
        raise RuntimeError("BOT_TOKEN is not set. Fill .env before running the bot.")

    return Settings(
        bot_token=bot_token,
        database_path=os.getenv("DATABASE_PATH", "makondo_search.sqlite3").strip() or "makondo_search.sqlite3",
        log_level=os.getenv("LOG_LEVEL", "INFO").strip().upper() or "INFO",
    )
