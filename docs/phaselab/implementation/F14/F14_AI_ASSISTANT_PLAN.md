# F14 AI Assistant Plan

- **Endpoints:** `POST /api/v1/assistant/query` (authenticated, `org_id` tenant-isolated).
- **Grounding:** Must retrieve persisted `analytics/evidence.py` records and cite `match_id`, `job_id`, and metric provenance (`MEASURED`/`PREDICTED`/`INFERRED`).
