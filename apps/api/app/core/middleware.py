from __future__ import annotations

import uuid

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Receive, Scope, Send
from structlog.contextvars import bind_contextvars, clear_contextvars


class RequestContextMiddleware:
    """Pure ASGI middleware — deliberately not `BaseHTTPMiddleware`.

    `BaseHTTPMiddleware` runs the downstream app inside its own anyio task
    group tied to the request/response cycle, which has known interactions
    with FastAPI `BackgroundTasks` orphaning in some Starlette versions.
    Ticket creation relies on its background AI/dispatch job actually
    running, so this middleware (and RateLimitMiddleware) talk the ASGI
    protocol directly to avoid that risk entirely, even though the actual
    background-job bug found in this codebase turned out to be unrelated
    (a transaction-visibility race — see the comment in
    `api/v1/tickets.py::create_ticket` where the job is enqueued).
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        clear_contextvars()
        request_id = None
        for name, value in scope.get("headers", []):
            if name == b"x-request-id":
                request_id = value.decode("latin-1")
                break
        request_id = request_id or str(uuid.uuid4())
        bind_contextvars(request_id=request_id)
        scope.setdefault("state", {})
        scope["state"]["request_id"] = request_id

        async def send_wrapper(message: dict) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers["X-Request-ID"] = request_id
                headers["X-Content-Type-Options"] = "nosniff"
                headers["X-Frame-Options"] = "DENY"
                headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
            await send(message)

        await self.app(scope, receive, send_wrapper)
