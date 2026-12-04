# PHASELAB Data Dictionary

> **Inspection Note**: `database/migrations/` and `database/schemas/` currently contain no SQL schemas. All entities below are **`[PROPOSED]`** and subject to schema finalization in later phases.

| Entity | Status | Proposed Key Fields | Constraints / Relationships |
|---|---|---|---|
| **Match** | `[PROPOSED]` | `id` (UUID, PK), `competition` (TEXT), `kickoff_utc` (TIMESTAMPTZ), `home_team_id` (FK), `away_team_id` (FK) | `home_team_id != away_team_id` |
| **VideoSource** | `[PROPOSED]` | `id` (UUID, PK), `match_id` (FK), `uri` (TEXT, NOT NULL), `source_type` (TEXT) | References `Match(id)` |
| **VideoMetadata** | `[PROPOSED]` | `video_id` (PK/FK), `fps` (FLOAT > 0), `width` (INT > 0), `height` (INT > 0), `frame_count` (INT >= 0) | 1:1 with `VideoSource` |
| **Frame** | `[PROPOSED]` | `id` (BIGSERIAL, PK), `video_id` (FK), `frame_index` (INT >= 0), `timestamp_ms` (BIGINT >= 0) | Unique `(video_id, frame_index)` |
| **Detection** | `[PROPOSED]` | `id` (BIGSERIAL, PK), `frame_id` (FK), `class_label` (TEXT), `confidence` (FLOAT 0..1), `bbox_xyxy` (FLOAT[4]) | References `Frame(id)` |
| **TrackingObject** | `[PROPOSED]` | `id` (BIGSERIAL, PK), `video_id` (FK), `track_id` (BIGINT), `frame_id` (FK), `bbox_xyxy` (FLOAT[4]) | References `VideoSource(id)`, `Frame(id)` |
| **Team** | `[PROPOSED]` | `id` (UUID, PK), `name` (TEXT, NOT NULL), `primary_color` (TEXT, NULLABLE) | — |
| **Player** | `[PROPOSED]` | `id` (UUID, PK), `team_id` (FK), `jersey_number` (INT, NULLABLE), `full_name` (TEXT, NOT NULL) | References `Team(id)` |
| **PlayerIdentityAssociation** | `[PROPOSED]` | `id` (BIGSERIAL, PK), `tracking_object_id` (FK), `player_id` (FK), `confidence` (FLOAT 0..1), `verified` (BOOLEAN) | Distinguishes track from verified identity |
| **PitchCoordinates** | `[PROPOSED]` | `id` (BIGSERIAL, PK), `tracking_object_id` (FK), `x_m` (FLOAT), `y_m` (FLOAT), `z_m` (FLOAT, NULLABLE) | Pitch-relative metres |
| **AnalyticsOutput** | `[PROPOSED]` | `id` (UUID, PK), `match_id` (FK), `metric_name` (TEXT), `payload` (JSONB), `created_at` (TIMESTAMPTZ) | References `Match(id)` |
| **ProcessingJob** | `[PROPOSED]` | `id` (UUID, PK), `video_id` (FK), `status` (TEXT), `started_at` (TIMESTAMPTZ, NULLABLE), `finished_at` (TIMESTAMPTZ, NULLABLE) | Tracks pipeline execution |
