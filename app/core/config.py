from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # --- LLM ---
    groq_api_key: str
    groq_model: str = "llama-3.3-70b-versatile"
    groq_max_retries: int = 2
    groq_timeout_seconds: float = 30.0

    # --- App behaviour ---
    max_revisions: int = 2
    audit_db_path: str = "./data/audit.db"

    # --- Server ---
    host: str = "0.0.0.0"
    port: int = 8000
    env: str = "development"

    # --- CORS ---
    allowed_origins: str = "http://localhost:3000"

    # --- Auth / rate limiting ---
    api_auth_key: str | None = None
    rate_limit_per_minute: int = 30

    # --- Logging ---
    log_level: str = "INFO"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def allowed_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]

    @property
    def is_production(self) -> bool:
        return self.env.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    """Settings are read once and cached; import get_settings() wherever
    config is needed instead of re-reading the environment each time."""
    return Settings()