# Redis Security Report
- `create_app()` pings Redis on startup when `PHASELAB_REDIS_URL` is set (`redis_unreachable_fail_closed: True`).
- `PHASELAB_ENV=production` without `PHASELAB_REDIS_URL` raises `RuntimeError` (`prod_no_redis_rejected: True`).
- `RedisRevokedTokenStore` uses `SETEX phaselab:revoked:{jti} 3600 1`.
