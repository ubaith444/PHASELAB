# PHASELAB — Video Ingestion & File Validation (Phase 1.1.1)

## Ingestion Flow
1. **Path & File Validation**: Rejects null bytes, `..` traversal segments, non-existent paths, non-regular files (directories/devices), 0-byte files, and unreadable files.
2. **Filename Sanitization**: Extracts and sanitizes the basename for metadata (`original_filename`); user-supplied paths are never used for storage destinations.
3. **Size Check**: Enforces `ingestion.max_file_size_bytes`.
4. **Content-Based Format Validation**: Inspects container magic bytes (`ftyp` for MP4/MOV, EBML `\x1a\x45\xdf\xa3` for MKV, `RIFF....AVI ` for AVI) and verifies compatibility with the file extension and `ingestion.allowed_formats`. Independent of FFprobe/decoding.
5. **Integrity & Deduplication**: Computes SHA-256 via `phaselab.video.integrity.compute_sha256` and checks `IngestionMetadataStore` for existing hashes.
6. **Atomic Immutable Storage**: Generates `vid_<uuid4>` and stores at `<storage_dir>/<id[:2]>/<id>.<container>` using a same-filesystem temp file, `os.fsync`, post-write SHA-256 verification, `os.replace`, and read-only (`0o444`) permissions.

## Configuration
Configured under `IngestionSettings` in `phaselab.config.settings`:
- `allowed_formats`: `("mp4", "mov", "mkv", "avi")`
- `max_file_size_bytes`: `10737418240` (10 GiB)
- `storage_dir`: `"datasets/raw/ingested"`

## Structured Errors
All errors inherit from `VideoIngestionError` (with `.code`, `.message`, `.details`, `.to_dict()`):
- `InvalidFileError` (`INVALID_FILE`)
- `PermissionDeniedError` (`PERMISSION_DENIED`)
- `OversizedFileError` (`OVERSIZED_FILE`)
- `UnsupportedFormatError` (`UNSUPPORTED_FORMAT`)
- `DuplicateVideoError` (`DUPLICATE_VIDEO`)
- `UnsafePathError` (`UNSAFE_PATH`)
- `StorageError` (`STORAGE_ERROR`)

## Test Execution
```bash
pytest python/tests/test_video_ingestion.py -v
```

## Database Migration & Live Verification
- **Alembic Revision:** `a5b790c373e2` (`p1_1_1_ingested_videos`, revises `7e05bed5bb2e`)
- **Table:** `ingested_videos` (`video_id` PK, `sha256` unique index `ix_ingested_videos_sha256`, `storage_path` unique constraint `ingested_videos_storage_path_key`, `ingested_at` `DateTime(timezone=True)`)
- **Verification:** `alembic upgrade head`, `alembic downgrade -1`, and `alembic upgrade head` succeeded against PostgreSQL database `phaselab`; live `IngestedVideoORM` insert/query/rollback verified.
