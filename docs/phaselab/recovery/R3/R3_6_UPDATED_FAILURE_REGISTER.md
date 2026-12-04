# R3.6 Updated Failure Register

- **Resolved:** Removed hardcoded DB URLs from `delivery/api.py` and `delivery/worker.py` in favor of `get_database_url()`.
- **Note:** `.env` on this machine has `PHASELAB_DATABASE_PORT=5433`, which causes `test_config.py::test_successful_yaml_loading_and_schema` (expecting `5432`) to fail unless `PHASELAB_DATABASE_PORT=5432` is set in `.env`.
