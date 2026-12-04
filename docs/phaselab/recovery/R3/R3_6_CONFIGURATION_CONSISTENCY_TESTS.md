# R3.6 Configuration Consistency Tests

- Verified `get_database_url()` respects `PHASELAB_DATABASE_PORT=5432` and `PHASELAB_DATABASE_NAME=phaselab_r35_test` (`canonical_url_ok`, Exit 0).
- All `delivery/api.py` and `delivery/worker.py` tests pass with `get_database_url()`.
