from __future__ import annotations

import os
from typing import Any

from pydantic_settings import BaseSettings, SettingsConfigDict


PLAN_LIMITS: dict[str, dict[str, int]] = {
    "starter": {"leads": 500, "users": 3, "ai_gen": 100},
    "growth": {"leads": 2000, "users": 10, "ai_gen": 500},
    "business": {"leads": 10000, "users": 50, "ai_gen": 2000},
}

PLAN_PRICING_INR: dict[str, int] = {
    "starter": 999,
    "growth": 1999,
    "business": 3999,
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://user:password@localhost:5432/leadpilot"
    DATABASE_URL_SYNC: str = "postgresql+psycopg2://user:password@localhost:5432/leadpilot"
    DB_POOL_SIZE: int = 5
    DB_MAX_OVERFLOW: int = 10
    DB_SSL_REQUIRE: bool = False
    DB_STATEMENT_CACHE_SIZE: int | None = None

    # JWT & Cookies
    SECRET_KEY: str = "change-me-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    ACCESS_COOKIE_NAME: str = "leadpilot_access_token"
    REFRESH_COOKIE_NAME: str = "leadpilot_refresh_token"
    CSRF_COOKIE_NAME: str = "leadpilot_csrf_token"
    COOKIE_DOMAIN: str = ""
    COOKIE_SAMESITE: str = "lax"
    COOKIE_SECURE: bool | None = None

    # Distributed Rate Limiting / Token Revocation
    REDIS_URL: str = ""
    REDIS_FAIL_CLOSED_IN_PRODUCTION: bool = True
    REDIS_CONNECT_TIMEOUT: float = 5.0
    REDIS_SOCKET_TIMEOUT: float = 5.0

    # Supabase
    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""

    # AI
    AI_PROVIDER: str = "anthropic"
    AI_MODEL: str = "claude-3-5-haiku-20241022"
    AI_API_KEY: str = ""

    # Email
    EMAIL_PROVIDER: str = "console"  # "console" | "smtp" | "resend"
    RESEND_API_KEY: str = ""
    RESEND_FROM_ADDRESS: str = "onboarding@resend.dev"
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_ADDRESS: str = "noreply@leadpilot.ai"
    FRONTEND_URL: str = "http://localhost:3000"
    INVITE_EXPIRE_DAYS: int = 7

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

    @property
    def async_database_url(self) -> str:
        """Normalize Postgres URL for SQLAlchemy + asyncpg (strips ?sslmode= which asyncpg rejects)."""
        url = self.DATABASE_URL
        if url.startswith("postgres://"):
            url = "postgresql+asyncpg://" + url[len("postgres://"):]
        elif url.startswith("postgresql://"):
            url = "postgresql+asyncpg://" + url[len("postgresql://"):]
        # Strip sslmode query param (handled via connect_args in database.py)
        for param in ("?sslmode=require&", "&sslmode=require", "?sslmode=require", "?ssl=require&", "&ssl=require", "?ssl=require"):
            if param in url:
                url = url.replace(param, "?" if param.endswith("&") and param.startswith("?") else "")
        return url

    @property
    def sync_database_url(self) -> str:
        """Normalize Postgres URL for Alembic + psycopg2."""
        url = self.DATABASE_URL_SYNC
        if url.startswith("postgres://"):
            url = "postgresql+psycopg2://" + url[len("postgres://"):]
        elif url.startswith("postgresql://"):
            url = "postgresql+psycopg2://" + url[len("postgresql://"):]
        elif url.startswith("postgresql+asyncpg://"):
            url = "postgresql+psycopg2://" + url[len("postgresql+asyncpg://"):]
        return url

    @property
    def async_ssl_required(self) -> bool:
        return self.DB_SSL_REQUIRE or ("sslmode=require" in self.DATABASE_URL) or ("ssl=require" in self.DATABASE_URL)


settings = Settings()
