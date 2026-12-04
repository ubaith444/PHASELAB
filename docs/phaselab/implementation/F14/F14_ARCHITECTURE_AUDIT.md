# F14 Architecture Audit

- **Existing Python Modules:** `models/detection/`, `tracking/bytetrack.py`, `spatial/calibration.py`, `spatial/pitch.py`, `analytics/` (`physical.py`, `formation.py`, `possession.py`, `tactical.py`, `reporting.py`, `evidence.py`), `advanced/tactical_ai.py`.
- **Database (`database/models.py`):** Has `MatchORM`, `CameraORM`, `VideoORM`, `IngestedVideoORM`, `ProcessingJobORM`. Missing: `PlayerORM`, `TrackORM`, `ReportORM`.
- **API (`delivery/api.py`):** 0 endpoints for Players, Tactical, Reports, or AI Assistant.
