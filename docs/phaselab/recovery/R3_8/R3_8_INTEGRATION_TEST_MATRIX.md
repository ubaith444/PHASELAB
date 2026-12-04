# R3.8 Integration Test Matrix
- **Real Infra (`5432`/`6379`):** `test_foundation_integration.py` (5/5), 10-thread concurrent idempotency, outbox recovery (`dispatch_pending_outbox`), Alembic migrations.
- **In-Process `TestClient`:** `test_phase18_delivery.py`, `test_phase51_security.py`.
