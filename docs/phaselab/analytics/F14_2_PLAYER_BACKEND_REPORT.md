# F14.2 Player Backend Report
- `PlayerORM` (`players` table) exists in `python/src/phaselab/database/models.py` and PostgreSQL (`3f4ce7c564d0_r3_14_16_players_reports.py`).
- `GET /api/v1/players` enforces `require_auth` and `org_id` tenant isolation.
