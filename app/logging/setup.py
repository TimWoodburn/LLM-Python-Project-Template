"""Structlog configuration for the application.

Call ``configure_logging()`` once at application startup (e.g. in the FastAPI
lifespan or ``main.py``) before any loggers are created.

Environment variables
---------------------
LOG_FORMAT  : ``pretty`` (default, coloured console) | ``json`` (machine-readable)
LOG_LEVEL   : ``debug`` | ``info`` (default) | ``warning`` | ``error`` | ``critical``
SERVICE_NAME: Name stamped on every log line. Set per-service in docker-compose.yml.
"""

from __future__ import annotations

import logging
import os
import sys

import structlog


def configure_logging() -> None:
    """Configure structlog and the stdlib logging bridge.

    Must be called once before any loggers are acquired.  Subsequent calls are
    safe but have no effect (structlog caches configuration on first use).
    """
    log_format: str = os.getenv("LOG_FORMAT", "pretty").lower()
    log_level_name: str = os.getenv("LOG_LEVEL", "info").upper()
    log_level: int = getattr(logging, log_level_name, logging.INFO)
    service_name: str = os.getenv("SERVICE_NAME", "app")

    # Processors applied to every log record regardless of renderer.
    shared_processors: list[structlog.types.Processor] = [
        # Pull bound context vars (e.g. request_id) set by middleware.
        structlog.contextvars.merge_contextvars,
        # Stamp every line with the service name from the environment.
        structlog.processors.CallsiteParameterAdder(
            [structlog.processors.CallsiteParameter.FUNC_NAME]
        ),
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        # Inject service name as a fixed bound value.
        _add_service_field(service_name),
        structlog.processors.StackInfoRenderer(),
    ]

    if log_format == "json":
        # Machine-readable: one compact JSON object per line.
        # Compatible with Loki, Datadog, CloudWatch, ELK out of the box.
        processors: list[structlog.types.Processor] = shared_processors + [
            structlog.processors.dict_tracebacks,
            structlog.processors.JSONRenderer(),
        ]
    else:
        # Human-readable: coloured, aligned output for local development.
        processors = shared_processors + [
            structlog.dev.ConsoleRenderer(colors=True),
        ]

    structlog.configure(
        processors=processors,
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(file=sys.stdout),
        cache_logger_on_first_use=True,
    )

    # Bridge stdlib ``logging`` (used by uvicorn, boto3, etc.) into structlog
    # so all log output flows through one pipeline.
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=log_level,
    )


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    """Return a structlog logger, optionally named.

    Usage::

        from app.logging import get_logger

        log = get_logger(__name__)

        log.info("item_created", item_id=str(item.id), name=item.name)
        log.warning("quota_exceeded", user_id=user_id, limit=quota)
        log.error("storage_failure", exc_info=True, bucket=bucket_name)

    All context bound by ``RequestLoggingMiddleware`` (e.g. ``request_id``)
    is automatically included — you never need to pass it manually.
    """
    return structlog.get_logger(name)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _add_service_field(service_name: str) -> structlog.types.Processor:
    """Return a processor that stamps ``service`` on every log record."""

    def processor(
        logger: object,  # noqa: ARG001
        method: str,  # noqa: ARG001
        event_dict: structlog.types.EventDict,
    ) -> structlog.types.EventDict:
        event_dict.setdefault("service", service_name)
        return event_dict

    return processor
