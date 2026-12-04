# R3.1 Restart Persistence Report

- Created a match on `TestClient(create_app())` instance 1 (`c1`), then queried `GET /api/v1/matches` on a new `TestClient(create_app())` instance 2 (`c2`).
- **Result:** `persisted_across_restart: True` (Exit 0).
