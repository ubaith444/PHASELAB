# Security Validation Report (Updated)

**Date:** 2026-12-04  

| Check | Status | Evidence |
|---|---|---|
| Redis fail-closed when `PHASELAB_REDIS_URL` unreachable | `VALIDATED` | `redis_unreachable_fail_closed: True` |
| Production startup without Redis rejected | `VALIDATED` | `prod_no_redis_rejected: True` (`RuntimeError`) |
| Production JWT secret >= 32 chars enforced | `VALIDATED` | `prod_weak_jwt_rejected: True` (`ValueError`) |
| Multi-instance Redis revocation | `VALIDATED` | `c1_revoke: 200`, `c2_me_after_revoke: 401` |
| Backend regression suite (`pytest`) | `VALIDATED` | **24 passed** (Exit 0) |
