# PHASELAB Licensing & Footage Governance Policy (M1)

## 1. Core Principles
- **Never assume publicly accessible footage is legally reusable.** Every video source must have explicit provenance, rights holder, license type, and evidence reference.
- **Default to `PENDING_REVIEW`.** Unverified permissions are marked `PENDING_REVIEW` and blocked from research processing until explicitly `APPROVED` with `research_permission=ALLOWED`.
- **No fabricated metadata or evidence.** Technical metadata must be extracted directly from the media file via `ffprobe` (`phaselab.video.probe_video`) and integrity verified via SHA-256 (`phaselab.video.compute_sha256`).
- **Keep raw footage out of Git.** Original video files belong in `datasets/raw/` (gitignored) and are referenced by `relative_path` and `sha256` in the inventory.

## 2. Supported Video Containers
- `.mp4`
- `.mov`
- `.mkv`
- `.avi`

All other extensions are rejected by `validate_container()` and `probe_video()`.

## 3. Source Rights Registry
Implemented in `phaselab.video.registry.SourceRightsRegistry`:
- `source_id`, `name`, `source_url_or_ref`, `rights_holder`, `license_type`
- Permissions: `research_permission`, `commercial_permission`, `derivative_permission`, `redistribution_permission` (`ALLOWED`, `DENIED`, `PENDING_REVIEW`, `RESTRICTED`)
- `territory`, `expiry_date`, `evidence_ref`, `approval_status` (`APPROVED`, `PENDING_REVIEW`, `BLOCKED`, `EXPIRED`), `restrictions`

## 4. Footage Inventory & Integrity
Implemented in `phaselab.video.registry.FootageInventory`:
- Stores `footage_id`, `source_id`, `relative_path`, `sha256`, `file_size_bytes`, and `VideoStreamMetadata` (`codec_name`, `width`, `height`, `avg_fps`, `r_fps`, `duration_sec`, `timebase`, `pixel_format`, `rotation`, `frame_rate_mode`).
