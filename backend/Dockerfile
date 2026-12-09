# syntax=docker/dockerfile:1
# =============================================================================
# LeadPilot AI — Backend Dockerfile
# =============================================================================

# -----------------------------------------------------------------------------
# Stage 1: base — shared layer
# -----------------------------------------------------------------------------
FROM python:3.14-slim AS base

LABEL maintainer="Ethicbids Technologies <dev@ethicbids.com>"
LABEL org.opencontainers.image.title="LeadPilot AI Backend"
LABEL org.opencontainers.image.description="FastAPI backend for LeadPilot AI"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Install OS dependencies (psycopg2 binary deps)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# -----------------------------------------------------------------------------
# Stage 2: builder — install Python dependencies
# -----------------------------------------------------------------------------
FROM base AS builder

COPY requirements.txt .
RUN pip install --default-timeout=120 --retries 10 --upgrade pip && \
    pip install --default-timeout=120 --retries 10 --prefix=/install -r requirements.txt

# -----------------------------------------------------------------------------
# Stage 3: development — includes dev reload
# -----------------------------------------------------------------------------
FROM base AS development

COPY --from=builder /install /usr/local
COPY . .

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

# -----------------------------------------------------------------------------
# Stage 4: production — lean final image
# -----------------------------------------------------------------------------
FROM base AS production

COPY --from=builder /install /usr/local

# Copy only application code (no dev files)
COPY app/ ./app/
COPY alembic/ ./alembic/
COPY alembic.ini .

# Create non-root user
RUN addgroup --system --gid 1001 appgroup && \
    adduser --system --uid 1001 --gid 1001 appuser && \
    chown -R appuser:appgroup /app

USER appuser

EXPOSE 8000

CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers ${WEB_CONCURRENCY:-1}"]
