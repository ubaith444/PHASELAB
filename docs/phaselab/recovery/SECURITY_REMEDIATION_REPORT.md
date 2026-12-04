# Security Remediation Report

- **Redis Fail-Closed (`delivery/api.py`):** Removed silent `except Exception:` fallback to `set()` / `InMemoryJobQueue()`. When `PHASELAB_REDIS_URL` is set, `create_app()` pings Redis and fails startup if unreachable. When `PHASELAB_ENV=production`, `PHASELAB_REDIS_URL` is mandatory.
- **JWT Secret Hardening (`delivery/api.py`):** Enforced minimum 32-character secret when `PHASELAB_ENV=production` (12 chars in dev/test).
