import asyncio
import logging

from fastapi import FastAPI
from sqlalchemy import text
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.core.config import settings
from app.core.database import engine
from app.middleware.rate_limit import RateLimitMiddleware
from app.middleware.security_headers import SecurityHeadersMiddleware

# Router'lar — Phase 0
from app.api import auth, onboarding

# Router'lar — Phase 1 / 2 / 3
from app.api import account, agent, approvals, company, dashboard, finance, notifications, tables, tools_api


async def warn_if_rls_bypassed() -> None:
    try:
        async with engine.connect() as conn:
            row = await conn.execute(
                text("SELECT rolsuper OR rolbypassrls FROM pg_roles WHERE rolname = current_user")
            )
            if row.scalar():
                logger.warning(
                    "DATABASE_URL uses a superuser/BYPASSRLS role: Row-Level Security is NOT enforced."
                )
    except Exception:  # saglik kontrolu baslatmayi engellememeli
        logger.exception("Could not check the database role")


async def run_jobs_periodically() -> None:
    """Ayri worker'i olmayan barinmada (ucretsiz plan) hatirlatmalari web sureci uretir."""
    from app.tasks.notifications import run_daily_check

    while True:
        try:
            await run_daily_check()
        except Exception:
            logger.exception("Reminder check failed")
        await asyncio.sleep(6 * 60 * 60)  # ayni bildirim ayni gun tekrar eklenmez


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Uygulama başlangıç ve kapanış hook'ları."""
    # Startup
    print(f"🚀 Finva Backend başlatılıyor... [{settings.ENVIRONMENT}]")
    await warn_if_rls_bypassed()
    jobs = asyncio.create_task(run_jobs_periodically()) if settings.RUN_JOBS_IN_WEB else None
    yield
    # Shutdown
    if jobs:
        jobs.cancel()
    print("👋 Finva Backend kapatılıyor...")


logger = logging.getLogger("uvicorn.error")

app = FastAPI(
    title="Finva API",
    version="1.0.0",
    description="Ajan Destekli Finansal No-Code Platform — REST API + WebSocket",
    lifespan=lifespan,
    docs_url="/docs" if not settings.is_production else None,
    redoc_url="/redoc" if not settings.is_production else None,
)

# ─── Middleware (sıra önemli — request: aşağıdan yukarı, response: yukarıdan aşağı) ───
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
    allow_headers=["*"],
)

# ─── Router'lar ────────────────────────────────────────────────────────────────
app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(account.router, prefix="/api/auth", tags=["account"])
app.include_router(onboarding.router, prefix="/api/onboarding", tags=["onboarding"])

# Phase 1 Router'ları
app.include_router(tables.router, prefix="/api/tables", tags=["tables"])
app.include_router(dashboard.router, prefix="/api/dashboard", tags=["dashboard"])
app.include_router(tools_api.router, prefix="/api/tools", tags=["tools"])
app.include_router(company.router, prefix="/api/company", tags=["company"])
app.include_router(approvals.router, prefix="/api/approvals", tags=["approvals"])
app.include_router(notifications.router, prefix="/api/notifications", tags=["notifications"])
app.include_router(finance.router, prefix="/api/finance", tags=["finance"])
app.include_router(agent.router, prefix="/ws", tags=["agent"])


@app.get("/health", tags=["health"])
async def health_check():
    """Healthcheck endpoint — Docker ve Railway için."""
    return {"status": "ok", "environment": settings.ENVIRONMENT}
