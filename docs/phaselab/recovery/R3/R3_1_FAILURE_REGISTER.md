# R3.1 Failure Register

- `videos`, `jobs`, `artifacts`, and `revoked_jtis` in `delivery/api.py` still use in-memory dicts for unit-test compatibility; full ORM migration for those entities can follow in subsequent backend hardening.
