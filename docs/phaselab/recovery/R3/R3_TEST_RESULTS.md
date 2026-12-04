# R3 Test Results (Updated R3.1 Repeatability)

- `pytest python/tests/test_phase18_delivery.py -q` (Run 1): **2 passed in 2.88s** (Exit 0)
- `pytest python/tests/test_phase18_delivery.py -q` (Run 2): **2 passed in 2.58s** (Exit 0)
- **Fix:** `test_phase18_delivery.py` now generates a unique `idem_{uuid4().hex[:8]}` per run, eliminating PostgreSQL `processing_jobs` state collision on repeat runs.
