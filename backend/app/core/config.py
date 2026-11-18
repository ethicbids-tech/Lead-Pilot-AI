from __future__ import annotations

import os
from typing import Any

from pydantic_settings import BaseSettings, SettingsConfigDict


PLAN_LIMITS: dict[str, dict[str, int]] = {
    "starter": {"leads": 500, "users": 3, "ai_gen": 100},
    "growth": {"leads": 2000, "users": 10, "ai_gen": 500},
    "business": {"leads": 10000, "users": 50, "ai_gen": 2000},
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://user:password@localhost:5432/leadpilot"
    DATABASE_URL_SYNC: str = "postgresql+psycopg2://user:password@localhost:5432/leadpilot"

    # JWT
    SECRET_KEY: str = "change-me-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Supabase
    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""

    # AI
    AI_PROVIDER: str = "anthropic"
    AI_MODEL: str = "claude-3-5-haiku-20241022"
    AI_API_KEY: str = ""

    # App
    ENVIRONMENT: str = "development"
    CORS_ORIGINS: str = "http://localhost:3000"
    APP_NAME: str = "LeadPilot AI"
    APP_VERSION: str = "0.1.0"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",")]

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"


settings = Settings()
