from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.core.config import settings
from app.middleware.rate_limit import RateLimitMiddleware
from app.middleware.security_headers import SecurityHeadersMiddleware

# Router'lar — Phase 0
from app.api import auth, onboarding

# Router'lar — Phase 1 / 2 / 3
from app.api import agent, approvals, company, dashboard, finance, notifications, tables, tools_api


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Uygulama başlangıç ve kapanış hook'ları."""
    # Startup
    print(f"🚀 Finva Backend başlatılıyor... [{settings.ENVIRONMENT}]")
    yield
    # Shutdown
    print("👋 Finva Backend kapatılıyor...")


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
