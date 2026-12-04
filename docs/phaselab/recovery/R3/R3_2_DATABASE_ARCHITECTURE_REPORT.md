# R3.2 Database Architecture Report

- Removed runtime `Base.metadata.create_all(eng)` from `python/src/phaselab/delivery/api.py`.
- Alembic (`alembic upgrade head`, currently `a5b790c373e2 (head)`) is the sole authoritative schema-management mechanism.
