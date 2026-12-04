# R6 Match Workflow Report
- `POST /api/v1/matches` persists `MatchORM` to PostgreSQL; survives API restarts (`persisted_across_restart: True`).
- Frontend `/matches` wired to `apiClient.listMatches(token)`.
