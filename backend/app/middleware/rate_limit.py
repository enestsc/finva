import hashlib
import logging

from fastapi import Request, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
import redis.asyncio as aioredis
from app.core.config import settings
from app.security.auth import verify_token

# Rate limit storage (Redis kullanılır)
_redis_client: aioredis.Redis | None = None


async def get_redis() -> aioredis.Redis:
    global _redis_client
    if _redis_client is None:
        _redis_client = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
    return _redis_client


def client_ip(request: Request) -> str:
    """Guvenilen proxy sayisi kadar X-Forwarded-For'u sagdan okur.

    Sag uctaki deger bizim proxy'mizin ekledigidir; soldakiler istemciden
    gelebilecegi icin kullanilmaz.
    """
    hops = settings.TRUSTED_PROXY_HOPS
    if hops > 0:
        forwarded = [p.strip() for p in request.headers.get("x-forwarded-for", "").split(",") if p.strip()]
        if len(forwarded) >= hops:
            return forwarded[-hops]
    return request.client.host if request.client else "unknown"


def caller(request: Request) -> str:
    """Oturum varsa kullanici, yoksa IP: proxy arkasinda herkes tek kova olmasin."""
    token = request.cookies.get("access_token")
    if token:
        try:
            return f"user:{verify_token(token)['sub']}"
        except Exception:
            pass
    return f"ip:{client_ip(request)}"


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Redis tabanlı rate limiting:
    - Auth endpoints: 10 istek / dakika / IP
    - API endpoints:  100 istek / dakika / kullanıcı
    - Agent endpoints: 20 istek / dakika / kullanıcı
    """

    AUTH_LIMIT = 10
    API_LIMIT = 100
    AGENT_LIMIT = 20
    REFRESH_LIMIT = 30
    WINDOW = 60  # saniye

    async def dispatch(self, request: Request, call_next):
        if request.method == "OPTIONS":
            return await call_next(request)

        path = request.url.path

        if settings.LOG_FORWARDED_FOR and path.startswith("/api/auth"):
            logging.getLogger("uvicorn.error").info(
                "forwarded-for: %s", request.headers.get("x-forwarded-for", "")
            )

        # Rate limit key ve limit belirleme
        # Only credential-changing POSTs get the strict limit; /me and /ws-token
        # are fetched on every page load and count as normal API calls.
        if path == "/api/auth/refresh":
            # Oturum basina: baskasinin hatali girisleri oturumu dusurmesin.
            token = request.cookies.get("refresh_token") or client_ip(request)
            key = f"rl:refresh:{hashlib.sha256(token.encode()).hexdigest()[:32]}"
            limit = self.REFRESH_LIMIT
        elif path.startswith("/api/auth") and path != "/api/auth/logout" and request.method == "POST":
            key = f"rl:auth:{client_ip(request)}"
            limit = self.AUTH_LIMIT
        elif path.startswith("/ws/"):
            key = f"rl:agent:{caller(request)}"
            limit = self.AGENT_LIMIT
        else:
            key = f"rl:api:{caller(request)}"
            limit = self.API_LIMIT

        try:
            redis = await get_redis()
            current = await redis.incr(key)
            if current == 1:
                await redis.expire(key, self.WINDOW)

            if current > limit:
                return JSONResponse(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    content={"detail": "Çok fazla istek gönderildi. Lütfen bekle."},
                    headers={"Retry-After": str(self.WINDOW)},
                )
        except Exception:
            # Redis erişilemezse rate limit bypass et (graceful degradation)
            pass

        return await call_next(request)
