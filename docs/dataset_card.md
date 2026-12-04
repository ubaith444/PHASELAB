# PHASELAB Dataset Card (Phase 1.0)

## Overview
PHASELAB Phase 1.0 establishes a versioned, auditable football video dataset foundation without fabricating footage, annotations, or benchmark results.

## Task-Specific Datasets
1. **Player Detection** (`phaselab_eval_player_detection`)
2. **Ball Detection** (`phaselab_eval_ball_detection`)
3. **Player Tracking** (`phaselab_eval_player_tracking`)
4. **Team Classification** (`phaselab_eval_team_classification`)

## Data Governance & Provenance
- **Supported containers**: `.mp4`, `.mov`, `.mkv`, `.avi`
- **Integrity**: SHA-256 checksums (`phaselab.video.integrity`) and FFprobe stream inspection (`phaselab.video.probe`).
- **Licensing**: Tracked in `SourceRightsRegistry`; unverified sources default to `PENDING_REVIEW` and are blocked from research processing.
- **Splitting**: Match-level (`match_id`) deterministic splitting (`phaselab.datasets.evaluation`), keeping all cameras/clips of a match in one split and locking `TEST` matches.
