[${REPO_NAME}](../../README.md) > [Development](../development/README.md) > Networking
> *Version: 1.1.1 | Last Updated: 2026-03-08*

# Container Networking & Service Discovery

One of the most common challenges when scaling from a local script to a containerized service is the **"Localhost Disjoint"**—the assumption that services are reachable at `127.0.0.1`.

## 1. Docker Service Names
Inside a `docker-compose` network, containers do not reach each other via `localhost`. Instead, they use the **Service Name** defined in `docker-compose.yml`.

| Context | Address |
| --- | --- |
| **Inside a Container** | `http://backend:8000` |
| **From your Host Machine** | `http://localhost:8000` |
| **From a Browser (Client-side)** | `http://localhost:8000` |

### Example: Backend calling MinIO
If your backend needs to talk to a MinIO container named `minio` in your compose file:
- **WRONG:** `endpoint_url="http://localhost:9000"`
- **RIGHT:** `endpoint_url="http://minio:9000"`

## 2. The Browser Proxy Trap
If you are using a Frontend (React/Vue) or a Proxy (Nginx), remember:
- **Server-side calls** (e.g., Python `requests`) use **Service Names** (`http://backend`).
- **Client-side calls** (e.g., Browser `fetch`) use **Published Ports** (`http://localhost:8000`) or the Public Proxy URL.

## 3. Environment Variable Pattern
Always use environment variables for service URLs to allow seamless transition between local, Docker, and Production environments.

```python
# app/config.py
DATABASE_URL = os.getenv("DATABASE_URL", "mongodb://localhost:27017")
```

In `docker-compose.yml`:
```yaml
services:
  app:
    environment:
      - DATABASE_URL=mongodb://db:27017
```

---
[Back to Development Index](README.md)
