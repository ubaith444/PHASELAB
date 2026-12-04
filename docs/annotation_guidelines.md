# PHASELAB Annotation Guidelines (M4)

## 1. Canonical Labels & Attributes
- **Object Types (`ObjectType`)**: `PLAYER`, `BALL`, `PERSON`
- **Roles (`RoleType`, separate from object type)**: `GOALKEEPER`, `REFEREE`, `UNKNOWN`
- **Teams (`TeamSide`, separate from object type)**: `HOME`, `AWAY`, `UNKNOWN`
- **Visibility (`VisibilityState`)**: `VISIBLE`, `PARTIALLY_OCCLUDED`, `HEAVILY_OCCLUDED`, `TRUNCATED`, `UNCERTAIN`
- **Review Status (`ReviewStatus`)**: `UNREVIEWED`, `REVIEWED`, `APPROVED`, `DISPUTED`

## 2. Coordinate Conventions
- All bounding boxes use **`XYXY` absolute pixel coordinates** `(x1, y1, x2, y2)` on **original decoded frames** (`0 <= x1 < x2 <= frame_width`, `0 <= y1 < y2 <= frame_height`).
- `track_id` is a **temporal track identifier only** and must never be confused with real player identity.

## 3. Frame Statuses
- `UNANNOTATED`: Frame has not been annotated yet (`objects` must be empty).
- `REVIEWED_EMPTY`: Frame was reviewed by an annotator and confirmed to contain no target objects (`objects` must be empty).
- `ANNOTATED`: Frame contains annotated `objects`.

## 4. Task-Specific Protocols (`TaskProtocol`)
1. `PLAYER_DETECTION`: Annotate all visible/occluded `PLAYER` and `PERSON` instances with `XYXY` boxes.
2. `BALL_DETECTION`: Annotate `BALL` instances; never invent invisible ball locations.
3. `PLAYER_TRACKING`: Assign consistent temporal `track_id`s across continuous frames; break track IDs on cut edits or unrecoverable occlusion.
4. `TEAM_CLASSIFICATION`: Assign `TeamSide` (`HOME`, `AWAY`, `UNKNOWN`) and `RoleType` (`GOALKEEPER`, `REFEREE`, `UNKNOWN`) without guessing when unclear.

## 5. Export Adapters & Limitations
- **COCO (`export_coco_detection`)**: Converts `XYXY` to `[x, y, w, h]`. Semantic attributes (`role`, `team`, `visibility`, `uncertain`) are not part of standard COCO detection and remain in the PHASELAB canonical JSONL source of truth.
- **MOTChallenge (`export_mot_challenge`)**: Outputs 1-based frame index CSV lines (`frame,id,bb_left,bb_top,bb_width,bb_height,1,-1,-1,-1`). Objects without `track_id` are skipped.
