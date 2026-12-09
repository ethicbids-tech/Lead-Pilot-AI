<#
.SYNOPSIS
    Safe local development startup script for LeadPilot AI (Backend + Frontend).
.DESCRIPTION
    Checks environment files, validates database connectivity without resetting data,
    displays current Alembic migration status, and launches FastAPI + Next.js dev servers
    with clean child-process shutdown on exit.
#>
$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$BackendDir = Join-Path $RepoRoot "backend"
$FrontendDir = Join-Path $RepoRoot "frontend"

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host " LeadPilot AI — Local Development Startup" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

# 1. Check environment files
$BackendEnv = Join-Path $BackendDir ".env"
$FrontendEnv = Join-Path $FrontendDir ".env.local"
if (-not (Test-Path $BackendEnv)) {
    Write-Error "Missing $BackendEnv. Copy backend\.env.example to backend\.env and configure it first."
}
if (-not (Test-Path $FrontendEnv)) {
    Write-Error "Missing $FrontendEnv. Copy frontend\.env.example to frontend\.env.local and configure it first."
}

# 2. Check required backend settings & database connectivity (non-destructive)
Push-Location $BackendDir
try {
    $CheckScript = @'
import asyncio, sys
from sqlalchemy import text
from app.core.config import settings
from app.core.database import async_engine

missing = [k for k in ("DATABASE_URL", "DATABASE_URL_SYNC", "SECRET_KEY") if not getattr(settings, k, "")]
if missing:
    print("Missing required backend settings:", ", ".join(missing))
    sys.exit(1)

async def ping():
    async with async_engine.connect() as conn:
        await conn.execute(text("SELECT 1"))
    await async_engine.dispose()

asyncio.run(ping())
print(f"Database connectivity OK (ENVIRONMENT={settings.ENVIRONMENT}, AI={settings.AI_PROVIDER}, EMAIL={settings.EMAIL_PROVIDER})")
'@
    $CheckScript | python -
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Backend configuration or database connectivity check failed. Ensure PostgreSQL is running or DATABASE_URL is valid."
    }

    Write-Host "`nAlembic migration status:" -ForegroundColor Yellow
    python -m alembic current
} finally {
    Pop-Location
}

# 3. Start Backend & Frontend child processes with clean shutdown
$BackendProc = $null
$FrontendProc = $null
try {
    Write-Host "`nStarting FastAPI backend on http://127.0.0.1:8000 ..." -ForegroundColor Green
    $BackendProc = Start-Process -FilePath "python" -ArgumentList "-m", "uvicorn", "app.main:app", "--reload", "--host", "127.0.0.1", "--port", "8000" -WorkingDirectory $BackendDir -PassThru -NoNewWindow

    Write-Host "Starting Next.js frontend on http://127.0.0.1:3000 ..." -ForegroundColor Green
    $FrontendProc = Start-Process -FilePath "npm.cmd" -ArgumentList "run", "dev" -WorkingDirectory $FrontendDir -PassThru -NoNewWindow

    Write-Host "`nLeadPilot AI is running. Press Ctrl+C to stop both servers." -ForegroundColor Cyan
    while (-not $BackendProc.HasExited -and -not $FrontendProc.HasExited) {
        Start-Sleep -Seconds 1
    }
} finally {
    Write-Host "`nShutting down child processes..." -ForegroundColor Yellow
    if ($FrontendProc -and -not $FrontendProc.HasExited) {
        Stop-Process -Id $FrontendProc.Id -Force -ErrorAction SilentlyContinue
    }
    if ($BackendProc -and -not $BackendProc.HasExited) {
        Stop-Process -Id $BackendProc.Id -Force -ErrorAction SilentlyContinue
    }
    Write-Host "Shutdown complete." -ForegroundColor Green
}
