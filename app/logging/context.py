"""Request-scoped context variables for structured logging.

Provides async-safe storage of per-request values (e.g. ``request_id``) using
Python's ``contextvars`` module.  This is the mechanism that lets structlog
automatically include ``request_id`` on every log line emitted during a
request without the caller needing to thread it through manually.

How it works
------------
1. ``RequestLoggingMiddleware`` calls ``bind_request_context()`` at the start
   of each incoming request.
2. structlog's ``merge_contextvars`` processor (configured in ``setup.py``)
   merges the active context vars into every log record automatically.
3. When the request is done the ASGI framework discards the context — no
   cleanup required.

This is async-safe: each concurrent request has its own ``contextvars``
context, so there is no cross-request leakage even under high concurrency.
"""

from __future__ import annotations

import uuid

import structlog


def new_request_id() -> str:
    """Generate a fresh random UUID string suitable for use as a request ID."""
    return str(uuid.uuid4())


def bind_request_context(request_id: str, **extra: object) -> None:
    """Bind ``request_id`` (and any extra fields) into the structlog context.

    Must be called once per request, before any log statements are made.
    Clears any stale context from a previous request in the same thread/task.

    Args:
        request_id: The unique identifier for this request.
        **extra:    Additional key-value pairs to bind (e.g. ``user_id``).
    """
    structlog.contextvars.clear_contextvars()
    structlog.contextvars.bind_contextvars(request_id=request_id, **extra)


def clear_request_context() -> None:
    """Clear all context vars.  Called automatically at request teardown."""
    structlog.contextvars.clear_contextvars()
