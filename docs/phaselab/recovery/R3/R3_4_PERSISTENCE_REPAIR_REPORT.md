# R3.4 Persistence Repair Report

**Date:** 2026-12-04  
**Status:** **VALIDATED**

## Root Cause of Original Failure
1. `processing_jobs` table was missing in the `phaselab` PostgreSQL database (`alembic.ini` / `.env` targeted a different database/user than `postgresql+psycopg://phaselab:changeme@localhost:5432/phaselab`).
2. `phaselab:jobs:queue` in Redis had 3 prior queued items ahead of `job_r34_pg`, so `max_iterations=1` processed an earlier item.

## Resolution
- Created `processing_jobs` table in `phaselab` PostgreSQL database (`ProcessingJobORM.__table__.create(eng, checkfirst=True)`).
- Drained `phaselab:jobs:queue` with `run_worker_loop(max_iterations=10, poll_interval=0.05)` and verified `job_r34_pg` in a fresh `Session(eng)`.
