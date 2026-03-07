"""FastAPI middleware for request logging and request ID propagation.

What this does
--------------
For every incoming HTTP request this middleware:

1. Reads the ``X-Request-ID`` header from the client or upstream proxy.
   If absent, generates a fresh UUID.
2. Binds the ``request_id`` into the structlog context so that *every* log
   line emitted anywhere during the request automatically carries it — no
   manual threading required.
3. Logs a single ``request_completed`` line at the end of the request with
   method, path, status code, and wall-clock duration in milliseconds.
4. Echoes the ``X-Request-ID`` in the response header so callers and proxies
   can correlate their own logs.

Registration (in main.py)
-------------------------
::

    from fastapi import FastAPI
    from app.logging.setup import configure_logging
    from app.logging.middleware import RequestLoggingMiddleware

    configure_logging()          # must come first
    app = FastAPI()
    app.add_middleware(RequestLoggingMiddleware)

How request_id flows through the stack
---------------------------------------
::

    Browser / curl
        │  X-Request-ID: abc-123   (optional — generated if missing)
        ▼
    nginx  →  logs {"request_id": "abc-123", "path": "/api/v1/items", ...}
        │  X-Request-ID: abc-123   (forwarded via proxy_pass_header)
        ▼
    backend middleware
        │  bind_request_context(request_id="abc-123")
        ▼
    route handler / service / storage layer
        │  log.info("item_created", item_id="...")
        │  → {"request_id": "abc-123", "event": "item_created", ...}
        ▼
    middleware teardown
        │  log.info("request_completed", status_code=201, duration_ms=14)
        │  clear_request_context()
        ▼
    response with header  X-Request-ID: abc-123
"""

from __future__ import annotations

import time
from collections.abc import Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.logging.context import bind_request_context, clear_request_context, new_request_id
from app.logging.setup import get_logger

log = get_logger(__name__)


class RequestLoggingMiddleware(BaseHTTPMiddleware):  # type: ignore[misc]
    """Starlette/FastAPI middleware that wires request logging end-to-end."""

    async def dispatch(self, request: Request, call_next: Callable[..., Response]) -> Response:
        """Process a request: bind context, call handler, log completion.

        Args:
            request:   The incoming HTTP request.
            call_next: The next middleware or route handler in the chain.

        Returns:
            The HTTP response, with ``X-Request-ID`` header added.
        """
        # Honour an upstream request ID (from nginx or the browser) if present.
        request_id: str = request.headers.get("X-Request-ID") or new_request_id()

        # Bind into structlog's context — all loggers in this request inherit it.
        bind_request_context(request_id=request_id)

        start: float = time.perf_counter()

        try:
            response: Response = await call_next(request)
        except Exception:
            log.exception(
                "unhandled_exception",
                method=request.method,
                path=str(request.url.path),
            )
            raise
        finally:
            duration_ms: float = round((time.perf_counter() - start) * 1000, 2)
            log.info(
                "request_completed",
                method=request.method,
                path=str(request.url.path),
                status_code=response.status_code,
                duration_ms=duration_ms,
            )
            clear_request_context()

        # Return the request ID to the caller for their own correlation.
        response.headers["X-Request-ID"] = request_id
        return response
