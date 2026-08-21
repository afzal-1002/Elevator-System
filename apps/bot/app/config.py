from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # From @BotFather. Required — the bot exits at startup without it.
    telegram_bot_token: str = ""

    # Reach the api container directly (docker-compose service name), not
    # NEXT_PUBLIC_API_URL — this bot never runs in a browser.
    api_internal_url: str = "http://api:8000"
    # Used to build the "track your report" link sent back in chat.
    portal_url: str = "http://localhost:3000"
    # Sent as the X-Bot-Secret header on every /api/v1/bot/* call — must match
    # the API's own BOT_INTERNAL_SECRET, or those endpoints just 401.
    bot_internal_secret: str = ""

    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    return Settings()
