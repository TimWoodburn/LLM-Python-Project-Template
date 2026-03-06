[${REPO_NAME}](../../README.md) > [Development](README.md) > Logging Strategy
> *Version: 1.0.4 | Last Updated: 2026-03-06*

# Logging Strategy

This project uses **structured logging** via [`structlog`](https://www.structlog.org/) with a **`request_id` correlation pattern**. Every log line is a consistent, machine-readable record. Every log line emitted during an HTTP request automatically carries the same `request_id` — with zero effort from the developer.

This document explains how to use the logging system, how to read the output, and how to use it to debug effectively — both manually and with an LLM agent.

---

## 1. Architecture

```mermaid
graph LR
    A[Incoming Request] --> B[nginx\nJSON access log]
    B --> C[RequestLoggingMiddleware\ngenerates / accepts X-Request-ID\nbinds request_id to context]
    C --> D[Route Handler\nlog.info from anywhere]
    D --> E[Service Layer\nlog.debug, log.warning]
    E --> F[Storage Layer\nlog.info, log.error]
    F --> G[Response + X-Request-ID header]
    C --> H[request_completed log line\nmethod, path, status, duration_ms]
```

The key insight: **`request_id` is bound once** by the middleware and automatically included on every subsequent log line for that request. Developers never pass it manually.

---

## 2. How It Works

### 2.1 Three files, one pipeline

| File | Role |
|---|---|
| `app/logging/setup.py` | Configures `structlog` once at startup. Switches between pretty and JSON output. Bridges stdlib `logging` (uvicorn, boto3, etc.) through the same pipeline. |
| `app/logging/context.py` | Wraps Python's `contextvars` to hold per-request state. Async-safe: each concurrent request has its own isolated context. |
| `app/logging/middleware.py` | FastAPI middleware. Runs for every request: generates/reads `X-Request-ID`, binds it, logs completion, clears context. |

### 2.2 Registering the middleware (in `main.py`)

```python
from fastapi import FastAPI
from app.logging.setup import configure_logging
from app.logging.middleware import RequestLoggingMiddleware

configure_logging()          # Must be called FIRST, before any loggers are created.

app = FastAPI()
app.add_middleware(RequestLoggingMiddleware)
```

### 2.3 Getting a logger anywhere

```python
from app.logging import get_logger

log = get_logger(__name__)

# Good — uses a meaningful event string, passes context as keyword args.
log.info("item_created", item_id=str(item.id), name=item.name)
log.warning("quota_exceeded", user_id=user_id, limit=quota)
log.error("storage_failure", bucket=bucket_name, exc_info=True)

# Bad — the LLM equivalent of printf debugging. Banned.
print(f"Created item {item.id}")   # ❌ never do this
```

The `request_id` from the current request is **automatically included** on every line — you never need to pass it.

---

## 3. Log Output

### 3.1 Development (`LOG_FORMAT=pretty`)

Coloured, human-aligned output. Readable at a glance.

```
2026-03-06T15:39:04Z [info     ] request_completed  [middleware] duration_ms=14.2 method=POST path=/api/v1/items request_id=abc-123 service=backend status_code=201
2026-03-06T15:39:04Z [info     ] item_created       [service]    item_id=uuid-here name=Widget request_id=abc-123 service=backend
```

### 3.2 Production / CI (`LOG_FORMAT=json`)

One compact JSON object per line. Grep-able, Loki/Datadog-compatible.

```json
{"timestamp": "2026-03-06T15:39:04Z", "level": "info", "event": "request_completed", "service": "backend", "request_id": "abc-123", "method": "POST", "path": "/api/v1/items", "status_code": 201, "duration_ms": 14.2}
{"timestamp": "2026-03-06T15:39:04Z", "level": "info", "event": "item_created", "service": "backend", "request_id": "abc-123", "item_id": "uuid-here", "name": "Widget"}
```

### 3.3 Environment variables

| Variable | Values | Default | Effect |
|---|---|---|---|
| `LOG_FORMAT` | `pretty` \| `json` | `pretty` | Output renderer |
| `LOG_LEVEL` | `debug` \| `info` \| `warning` \| `error` | `info` | Minimum level to emit |
| `SERVICE_NAME` | any string | `app` | Stamped on every log line |

Set per-service in `docker-compose.yml`. Change `LOG_FORMAT=json` in CI pipelines.

---

## 4. The Standard Log Fields

Every log line always carries these fields:

| Field | Source | Example |
|---|---|---|
| `timestamp` | structlog `TimeStamper` | `2026-03-06T15:39:04Z` |
| `level` | structlog | `info` |
| `event` | developer-supplied string | `item_created` |
| `service` | `SERVICE_NAME` env var | `backend` |
| `request_id` | middleware-generated UUID | `abc-123-...` |

Additional fields are passed as keyword arguments by the developer: `item_id`, `duration_ms`, `bucket`, etc.

---

## 5. Debugging with the Log Pattern

This section explains how to investigate problems — both manually and when working with an LLM agent.

### 5.1 Viewing logs from a running stack

```bash
# All services, follow mode
docker compose logs -f

# Single service only
docker compose logs -f backend
docker compose logs -f nginx

# Last 100 lines from backend, then stop
docker compose logs --tail 100 backend

# Everything from the last 5 minutes
docker compose logs --since 5m
```

### 5.2 Finding a specific request across all containers

Every request shares a single `request_id`. Once you have it (from the browser's DevTools network tab, from an error response header, or from the logs), one command shows the complete story:

```bash
docker compose logs | grep "abc-123"
```

Output (across nginx and backend simultaneously):

```
nginx    | {"event":"access", "request_id":"abc-123", "path":"/api/v1/items", "status":500, ...}
backend  | {"event":"item_create_start", "request_id":"abc-123", ...}
backend  | {"event":"storage_failure", "request_id":"abc-123", "bucket":"items", ...}
backend  | {"event":"request_completed", "request_id":"abc-123", "status_code":500, "duration_ms":8}
```

You immediately see: nginx got a request, the backend started processing it, the storage layer failed, and the request completed with a 500. Root cause on one screen.

### 5.3 Filtering by event type

Because `event` is a consistent keyword string (not a free-text message), you can grep reliably:

```bash
# All errors in the backend
docker compose logs backend | grep '"level":"error"'

# All storage failures across all services
docker compose logs | grep '"event":"storage_failure"'

# All slow requests (requires jq)
docker compose logs backend | jq 'select(.duration_ms > 500)'

# All 5xx responses in nginx
docker compose logs nginx | grep '"status":5'
```

### 5.4 Debugging with an LLM agent

When something breaks and you are working with an LLM agent, this is the workflow:

**Step 1** — Run the failing operation, copy the error output:

```bash
docker compose logs backend --tail 50
```

Paste the output to the agent. Because every line is structured with `request_id`, `event`, and `service`, the agent immediately knows which container emitted each line and which lines belong to the same request.

**Step 2** — Agent identifies the `request_id` from the error line and asks:

```bash
docker compose logs | grep "<request_id>"
```

**Step 3** — The full cross-container trace is visible. The agent can see:

- Which service first encountered the problem (`service` field)
- The exact event that failed (`event` field)
- How long each stage took (`duration_ms`)
- Whether upstream services (nginx) saw the error or if it was internal

**Step 4** — Agent can ask for a narrower view if needed:

```bash
# Just the storage layer
docker compose logs backend | grep '"event":"minio'

# Just the failing request with full JSON for jq processing
docker compose logs | grep "<request_id>" | jq .
```

This pattern typically reduces debugging sessions from 10+ exchanges to 2-3.

### 5.5 What the agent cannot do without this pattern

Without structured logging, an agent receives:

```
Something went wrong while processing the request
Error: connection refused at minio:9000
Traceback (most recent call last): ...
```

There is no `request_id` to correlate lines, no `service` to know which container emitted it, no `event` to grep for, no `duration_ms` to spot slow operations. The agent must ask clarifying questions before it can even start diagnosing.

With structured logging, the agent reads the output and can diagnose in a single turn.

---

## 6. Rules and Conventions

> **These rules are enforced by code review and the LLM agent preferences. Violations will be rejected.**

1. **No `print()`**: All output must go through `get_logger()`. `print()` bypasses the structured pipeline and produces ungreppable, unattributed noise. Ruff rule `T201` enforces this.
2. **Use `event=` strings, not sentences**: `log.info("item_created")` not `log.info("The item was successfully created")`. Strings must be greppable constants.
3. **Pass context as kwargs**: `log.info("item_created", item_id=str(id))` not `log.info(f"item_created id={id}")`. Embedded values in the event string cannot be extracted by `jq`.
4. **Never log secrets**: No passwords, tokens, or PII in log lines. Log IDs and sanitised summaries only.
5. **Use `exc_info=True` for exceptions**: `log.error("db_failure", exc_info=True)` — this attaches the full traceback in a structured `exception` field, not as a wall of text.
6. **`debug` for internal state, `info` for business events**: Debug lines are stripped in production. Info lines always appear. Warning and above always warrant investigation.

---

## 7. Adding Context Beyond `request_id`

The middleware can be extended to bind additional per-request context. For example, once your authentication layer is in place:

```python
# In your auth dependency, after validating the JWT:
from app.logging.context import bind_request_context
import structlog

structlog.contextvars.bind_contextvars(user_id=str(current_user.id), role=current_user.role)
```

From that point forward, every log line for this request also carries `user_id` and `role` — zero changes to any other code.

---

[Back to Development](README.md) | [Back to Project Root](../../README.md)
