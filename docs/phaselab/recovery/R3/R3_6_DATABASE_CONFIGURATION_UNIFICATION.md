# R3.6 Database Configuration Unification

- Added canonical `get_database_url()` in `python/src/phaselab/config/__init__.py` (reads `PHASELAB_DATABASE_URL` override or `load_config().database`).
- Updated `python/src/phaselab/delivery/api.py` and `python/src/phaselab/delivery/worker.py` to use `get_database_url()`, eliminating hardcoded `localhost:5432` strings.
