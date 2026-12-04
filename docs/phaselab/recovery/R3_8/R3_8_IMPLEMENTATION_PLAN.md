# R3.8 Implementation Plan
1. Replace process-local `revoked_jtis` in `delivery/api.py` with Redis-backed revocation (`SETEX` / `EXISTS`) when Redis is available, keeping in-memory fallback for unit tests.
2. Add multi-instance revocation test.
