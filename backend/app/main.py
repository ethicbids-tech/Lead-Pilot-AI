from __future__ import annotations

import logging
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.exceptions import LeadPilotException
from app.core.logging_config import setup_logging, request_id_var
from app.core.rate_limit import auth_rate_limit_middleware

logger = logging.getLogger("leadpilot")


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    logger.info("LeadPilot AI starting up", extra={"request_id": "startup"})
    if settings.is_production:
        if settings.SECRET_KEY in ("change-me-in-production", "your-super-secret-key-change-in-production", ""):
            logger.warning("SECURITY WARNING: Default SECRET_KEY detected in production environment")
        if "*" in settings.cors_origins_list:
            logger.warning("SECURITY WARNING: Wildcard CORS origin detected in production environment")
    yield
    from app.core.database import async_engine
    from app.core.rate_limit import close_rate_limit_redis_client
    from app.core.token_store import close_revocation_redis_client

    await close_revocation_redis_client()
    await close_rate_limit_redis_client()
    await async_engine.dispose()
    logger.info("LeadPilot AI shutting down", extra={"request_id": "shutdown"})


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url=None if settings.is_production else "/docs",
    redoc_url=None if settings.is_production else "/redoc",
    openapi_url=None if settings.is_production else "/openapi.json",
)

@app.middleware("http")
async def security_headers_middleware(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault(
        "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
    )
    return response


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    request_id = str(uuid.uuid4())[:8]
    token = request_id_var.set(request_id)
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    request_id_var.reset(token)
    return response


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    return await auth_rate_limit_middleware(request, call_next)


# CORS (added after @app.middleware decorators so it wraps outermost, including 429/error responses)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Exception handlers
@app.exception_handler(LeadPilotException)
async def leadpilot_exception_handler(request: Request, exc: LeadPilotException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
    )


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )


# Routers
from app.api.v1.auth import router as auth_router
from app.api.v1.organisations import router as org_router
from app.api.v1.users import router as users_router
from app.api.v1.leads import router as leads_router
from app.api.v1.pipeline import router as pipeline_router
from app.api.v1.followups import router as followups_router
from app.api.v1.ai import router as ai_router
from app.api.v1.recovery import router as recovery_router
from app.api.v1.reports import router as reports_router
from app.api.v1.notifications import router as notifications_router

app.include_router(auth_router, prefix="/api/v1")
app.include_router(org_router, prefix="/api/v1")
app.include_router(users_router, prefix="/api/v1")
app.include_router(leads_router, prefix="/api/v1")
app.include_router(pipeline_router, prefix="/api/v1")
app.include_router(followups_router, prefix="/api/v1")
app.include_router(ai_router, prefix="/api/v1")
app.include_router(recovery_router, prefix="/api/v1")
app.include_router(reports_router, prefix="/api/v1")
app.include_router(notifications_router, prefix="/api/v1")


@app.get("/health")
@app.get("/api/v1/health")
async def health():
    return {"status": "ok", "version": settings.APP_VERSION}


@app.get("/ready")
@app.get("/api/v1/ready")
async def readiness():
    """Verify system readiness and database/Redis connectivity (without exposing secrets)."""
    try:
        from sqlalchemy import text
        from app.api.v1.dependencies import get_db
        from app.core.database import AsyncSessionLocal

        override = app.dependency_overrides.get(get_db)
        if override is not None:
            async for session in override():
                await session.execute(text("SELECT 1"))
                break
        else:
            async with AsyncSessionLocal() as session:
                await session.execute(text("SELECT 1"))

        payload: dict[str, str] = {
            "status": "ready",
            "version": settings.APP_VERSION,
            "database": "connected",
        }
        if settings.REDIS_URL:
            from app.core.token_store import _get_redis_client

            try:
                client = _get_redis_client()
                await client.ping()
                payload["redis"] = "connected"
            except Exception as redis_exc:
                logger.error("Readiness Redis check failed: %s", type(redis_exc).__name__)
                if settings.is_production and settings.REDIS_FAIL_CLOSED_IN_PRODUCTION:
                    return JSONResponse(
                        status_code=503,
                        content={"status": "not_ready", "database": "connected", "redis": "disconnected"},
                    )
                payload["redis"] = "degraded"
        return payload
    except Exception as e:
        logger.error("Readiness check failed: %s", type(e).__name__)
        return JSONResponse(
            status_code=503,
            content={"status": "not_ready", "database": "disconnected"},
        )
