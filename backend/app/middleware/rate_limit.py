from fastapi import Request, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
import redis.asyncio as aioredis
from app.core.config import settings

# Rate limit storage (Redis kullanılır)
_redis_client: aioredis.Redis | None = None


async def get_redis() -> aioredis.Redis:
    global _redis_client
    if _redis_client is None:
        _redis_client = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
    return _redis_client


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
    WINDOW = 60  # saniye

    async def dispatch(self, request: Request, call_next):
        if request.method == "OPTIONS":
            return await call_next(request)

        path = request.url.path

        # Rate limit key ve limit belirleme
        # Only credential-changing POSTs get the strict limit; /me and /ws-token
        # are fetched on every page load and count as normal API calls.
        if path.startswith("/api/auth") and request.method == "POST":
            key = f"rl:auth:{request.client.host}"
            limit = self.AUTH_LIMIT
        elif path.startswith("/ws/"):
            key = f"rl:agent:{request.client.host}"
            limit = self.AGENT_LIMIT
        else:
            key = f"rl:api:{request.client.host}"
            limit = self.API_LIMIT

        try:
            redis = await get_redis()
            current = await redis.incr(key)
            if current == 1:
                await redis.expire(key, self.WINDOW)

            if current > limit:
                return JSONResponse(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    content={"detail": "Çok fazla istek gönderildi. Lütfen bekleyin."},
                    headers={"Retry-After": str(self.WINDOW)},
                )
        except Exception:
            # Redis erişilemezse rate limit bypass et (graceful degradation)
            pass

        return await call_next(request)
