from functools import lru_cache
from typing import Literal

from pydantic import computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    postgres_db: str = "liftuj"
    postgres_user: str = "liftuj"
    postgres_password: str = "liftuj_dev_password"
    database_url: str = "postgresql+asyncpg://liftuj:liftuj_dev_password@localhost:5432/liftuj"

    jwt_secret: str = "change-me-in-development-only-32b"
    jwt_access_token_expire_minutes: int = 15
    jwt_refresh_token_expire_days: int = 30
    jwt_algorithm: str = "HS256"

    portal_url: str = "http://localhost:3000"
    backoffice_url: str = "http://localhost:3001"
    api_url: str = "http://localhost:8000"
    # Base t.me link for the reporting bot, e.g. "https://t.me/LiftujBot" — the
    # in-cabin poster's second QR code appends "?start=<elevator code>" to it.
    # Left blank, that QR code is simply omitted from the generated PDF.
    telegram_bot_url: str = ""
    # Same bot's token from @BotFather — the API calls Telegram's HTTPS API
    # directly (no dependency on apps/bot being up) to push a technician's
    # assignment notification. Left blank, assignment just skips the
    # notification silently (nothing to send to, nothing to send with).
    telegram_bot_token: str = ""
    # Shared secret apps/bot sends as the X-Bot-Secret header on the few
    # endpoints under /api/v1/bot/* — those act on a technician's behalf from
    # an unauthenticated chat, so they need their own guard rather than the
    # normal staff JWT-cookie auth. Left blank, that entire router 401s.
    bot_internal_secret: str = ""

    upload_dir: str = "./storage/uploads"
    max_upload_bytes: int = 10 * 1024 * 1024

    cookie_secure: bool = False
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    cors_origins: str = "http://localhost:3000,http://localhost:3001"

    seed_on_startup: bool = False
    app_env: str = "development"
    log_level: str = "INFO"

    @computed_field
    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @computed_field
    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
