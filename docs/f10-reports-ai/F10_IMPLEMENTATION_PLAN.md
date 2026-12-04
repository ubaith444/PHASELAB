# F10 Implementation Plan

1. Implement `/reports` route wrapped in `AppShell` with honest unavailable states.
2. Wire `canWrite(user?.role)` RBAC check for report generation controls.
3. Unblock full Report Viewer & AI Assistant once `/api/v1/reports` and `/api/v1/assistant/query` are implemented in FastAPI.
