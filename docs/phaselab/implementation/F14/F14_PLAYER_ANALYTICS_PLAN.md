# F14 Player Analytics Plan

- **Endpoints:** `GET /api/v1/players`, `GET /api/v1/players/{player_id}`, `GET /api/v1/matches/{match_id}/players/metrics`.
- **DB:** Add `PlayerORM` and `TrackORM` (linking `match_id`, `video_id`, `track_id`).
- **Provenance:** Separate `MEASURED` (calibrated speed/distance) from `PREDICTED` (detections).
