# F14 Report Generation Plan

- **Endpoints:** `POST /api/v1/reports`, `GET /api/v1/reports`, `GET /api/v1/reports/{report_id}`.
- **DB:** Add `ReportORM` storing `match_id`, `report_type`, `status`, `artifact_uri`, `created_at`.
- **Service:** Wire `analytics/reporting.py` to `ProcessingWorker`.
