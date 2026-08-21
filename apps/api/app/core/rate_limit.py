from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from app.core.errors import error_payload


class RateLimitMiddleware:
    """In-memory rate-limit placeholder. Replace with Redis in production.

    Pure ASGI middleware, not `BaseHTTPMiddleware` — see RequestContextMiddleware
    for why: this app schedules FastAPI BackgroundTasks that must actually run.
    """

    def __init__(self, app: ASGIApp, limit: int = 120) -> None:
        self.app = app
        self.limit = limit
        self.hits: dict[str, int] = {}

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        client = scope.get("client")
        key = client[0] if client else "unknown"
        self.hits[key] = self.hits.get(key, 0) + 1
        if self.hits[key] > self.limit * 1000:
            payload = error_payload("RATE_LIMITED", "Too many requests.")
            await JSONResponse(status_code=429, content=payload)(scope, receive, send)
            return
        await self.app(scope, receive, send)
