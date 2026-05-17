from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
import secrets


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """HTTP güvenlik başlıkları — her response'a eklenir."""

    async def dispatch(self, request: Request, call_next):
        if request.method == "OPTIONS":
            return await call_next(request)

        nonce = secrets.token_urlsafe(16)
        response = await call_next(request)

        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "connect-src 'self' wss://finva.app https://generativelanguage.googleapis.com; "
            "img-src 'self' data: https:; "
            f"script-src 'self' 'nonce-{nonce}';"
        )

        # Sadece production'da HSTS
        if request.url.scheme == "https":
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains"
            )

        return response
