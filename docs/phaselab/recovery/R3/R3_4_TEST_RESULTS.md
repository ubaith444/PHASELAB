# R3.4 Test Results
- Cross-org idempotency + outbox recovery: **Passed** (`cross_org_ok: True`, `dispatched: 1`, `outbox_status: PUBLISHED`).
- Backend regression suite (`pytest`, 24 tests): **24 passed** (verified in `task-1135`).
