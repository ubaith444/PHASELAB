# Remediation Backlog
1. **[MEDIUM]** Assert `iss == "phaselab"`, `aud == "phaselab-api"`, and `typ == "access"` in `decode_access_token()` (`delivery/security.py`).
2. **[LOW]** Replace `InMemoryRateLimiter` with Redis-backed rate limiting for multi-instance deployments.
