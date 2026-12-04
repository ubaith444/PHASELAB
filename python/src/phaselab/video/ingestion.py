"""Secure, atomic video ingestion and content-based file validation (Phase 1.1.1)."""

from __future__ import annotations

import os
import re
import stat
import tempfile
import uuid
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import TYPE_CHECKING, Any, Protocol

from pydantic import BaseModel, Field

from phaselab.video.integrity import compute_sha256, verify_sha256

if TYPE_CHECKING:
    from phaselab.config.settings import IngestionSettings

_CHUNK_SIZE = 1024 * 1024  # 1 MiB
_HEADER_READ_BYTES = 64
_UNSAFE_FILENAME_RE = re.compile(r"[^\w.\- ]+")

# ISO Base Media File Format (ISOBMFF) major brands
_MOV_BRANDS = frozenset({b"qt  "})
_MP4_BRANDS = frozenset(
    {
        b"isom",
        b"iso2",
        b"iso3",
        b"iso4",
        b"iso5",
        b"iso6",
        b"mp41",
        b"mp42",
        b"avc1",
        b"M4V ",
        b"M4A ",
        b"f4v ",
        b"dash",
    }
)


class ValidationStatus(str, Enum):
    """Ingestion validation outcome."""

    VALIDATED = "VALIDATED"
    REJECTED = "REJECTED"


class VideoIngestionError(Exception):
    """Base structured error for video ingestion failures."""

    def __init__(
        self,
        code: str,
        message: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details or {}

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "message": self.message,
            "details": self.details,
        }


class InvalidFileError(VideoIngestionError):
    """Raised when the source file is missing, empty, or not a regular file."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__("INVALID_FILE", message, details)


class PermissionDeniedError(VideoIngestionError):
    """Raised when source or storage permissions prevent safe ingestion."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__("PERMISSION_DENIED", message, details)


class OversizedFileError(VideoIngestionError):
    """Raised when a file exceeds the configured maximum upload size."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__("OVERSIZED_FILE", message, details)


class UnsupportedFormatError(VideoIngestionError):
    """Raised when file content or extension-content pair is unsupported."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__("UNSUPPORTED_FORMAT", message, details)


class DuplicateVideoError(VideoIngestionError):
    """Raised when a video with the same SHA-256 already exists."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__("DUPLICATE_VIDEO", message, details)


class UnsafePathError(VideoIngestionError):
    """Raised on path traversal, null bytes, or unsafe filenames."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__("UNSAFE_PATH", message, details)


class StorageError(VideoIngestionError):
    """Raised when atomic storage or immutability enforcement fails."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__("STORAGE_ERROR", message, details)


class IngestedVideoMetadata(BaseModel):
    """Traceable metadata record for an ingested video asset."""

    video_id: str = Field(min_length=1)
    original_filename: str = Field(min_length=1)
    container: str = Field(min_length=1)
    file_size_bytes: int = Field(gt=0)
    sha256: str = Field(min_length=64, max_length=64)
    ingested_at: datetime
    validation_status: ValidationStatus
    storage_path: str = Field(min_length=1)


class IngestionMetadataStore(Protocol):
    """Persistence interface for ingested video metadata and deduplication."""

    def get_by_sha256(self, sha256: str) -> IngestedVideoMetadata | None: ...

    def save(self, record: IngestedVideoMetadata) -> None: ...


class InMemoryIngestionStore:
    """Thread-unsafe in-memory metadata store for testing and local workflows."""

    def __init__(self) -> None:
        self._by_sha256: dict[str, IngestedVideoMetadata] = {}
        self._by_id: dict[str, IngestedVideoMetadata] = {}

    def get_by_sha256(self, sha256: str) -> IngestedVideoMetadata | None:
        return self._by_sha256.get(sha256)

    def save(self, record: IngestedVideoMetadata) -> None:
        self._by_sha256[record.sha256] = record
        self._by_id[record.video_id] = record


def sanitize_filename(raw_name: str) -> str:
    """Extract a safe basename for metadata without trusting user-supplied paths."""
    if not raw_name or "\x00" in raw_name:
        raise UnsafePathError("Filename is empty or contains null bytes.")
    if ".." in Path(raw_name).parts:
        raise UnsafePathError("Filename contains path traversal segments.", {"filename": raw_name})

    basename = Path(raw_name).name.strip()
    if not basename or basename in {".", ".."}:
        raise UnsafePathError("Filename does not resolve to a valid basename.", {"filename": raw_name})

    cleaned = _UNSAFE_FILENAME_RE.sub("_", basename).strip(" .")
    if not cleaned:
        raise UnsafePathError("Filename contains only unsafe characters.", {"filename": raw_name})
    return cleaned[:255]


def detect_container_from_header(header: bytes) -> str | None:
    """Identify container format from magic bytes (mp4, mov, mkv, avi)."""
    if len(header) >= 12 and header[4:8] == b"ftyp":
        brand = header[8:12]
        if brand in _MOV_BRANDS:
            return "mov"
        if brand in _MP4_BRANDS:
            return "mp4"
        return "mp4"

    if len(header) >= 4 and header[:4] == b"\x1a\x45\xdf\xa3":
        return "mkv"

    if len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"AVI ":
        return "avi"

    return None


def _validate_source_path(source_path: str | Path) -> Path:
    raw = str(source_path)
    if "\x00" in raw:
        raise UnsafePathError("Source path contains null bytes.")

    path = Path(raw)
    if ".." in path.parts:
        raise UnsafePathError("Source path contains traversal segments.", {"path": raw})

    if not path.exists():
        raise InvalidFileError(f"Source file does not exist: {path}", {"path": str(path)})

    try:
        st = path.stat()
    except PermissionError as exc:
        raise PermissionDeniedError(f"Cannot stat source file: {path}", {"path": str(path)}) from exc
    except OSError as exc:
        raise InvalidFileError(f"Cannot inspect source file: {path}", {"path": str(path)}) from exc

    if not stat.S_ISREG(st.st_mode):
        raise InvalidFileError(f"Source path is not a regular file: {path}", {"path": str(path)})

    if st.st_size <= 0:
        raise InvalidFileError(f"Source file is empty (0 bytes): {path}", {"path": str(path)})

    if not os.access(path, os.R_OK):
        raise PermissionDeniedError(f"Source file is not readable: {path}", {"path": str(path)})

    return path


def _validate_format(path: Path, allowed_formats: tuple[str, ...]) -> str:
    try:
        with path.open("rb") as handle:
            header = handle.read(_HEADER_READ_BYTES)
    except PermissionError as exc:
        raise PermissionDeniedError(f"Permission denied reading file header: {path}") from exc
    except OSError as exc:
        raise InvalidFileError(f"Failed to read file header: {path}") from exc

    detected = detect_container_from_header(header)
    if detected is None:
        raise UnsupportedFormatError(
            "Unrecognized or unsupported video container signature.",
            {"path": str(path)},
        )

    if detected not in allowed_formats:
        raise UnsupportedFormatError(
            f"Container '{detected}' is not enabled in configuration.",
            {"detected": detected, "allowed": list(allowed_formats)},
        )

    ext = path.suffix.lower().lstrip(".")
    if ext and ext != detected:
        # Allow .qt for mov if ever encountered, otherwise require exact match
        if not (detected == "mov" and ext == "qt"):
            raise UnsupportedFormatError(
                f"File extension '.{ext}' does not match detected container '{detected}'.",
                {"extension": ext, "detected": detected},
            )

    return detected


def _safe_storage_path(storage_dir: Path, video_id: str, container: str) -> Path:
    root = storage_dir.resolve()
    shard_dir = root / video_id[:2]
    dest = (shard_dir / f"{video_id}.{container}").resolve()
    if not dest.is_relative_to(root):
        raise UnsafePathError("Generated storage path escaped storage root.")
    if dest.exists():
        raise StorageError(f"Destination path already exists: {dest}")
    return dest


def _atomic_copy_immutable(src: Path, dest: Path, expected_sha256: str) -> None:
    try:
        dest.parent.mkdir(parents=True, exist_ok=True)
    except PermissionError as exc:
        raise PermissionDeniedError(f"Cannot create storage directory: {dest.parent}") from exc
    except OSError as exc:
        raise StorageError(f"Failed to create storage directory: {dest.parent}") from exc

    tmp_path: Path | None = None
    try:
        fd, tmp_name = tempfile.mkstemp(prefix=".ingest_", suffix=".tmp", dir=str(dest.parent))
        tmp_path = Path(tmp_name)
        with os.fdopen(fd, "wb") as dst_handle, src.open("rb") as src_handle:
            while chunk := src_handle.read(_CHUNK_SIZE):
                dst_handle.write(chunk)
            dst_handle.flush()
            os.fsync(dst_handle.fileno())

        if not verify_sha256(tmp_path, expected_sha256):
            raise StorageError("SHA-256 verification failed after atomic write.")

        os.replace(tmp_path, dest)
        tmp_path = None
        os.chmod(dest, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
    except PermissionError as exc:
        raise PermissionDeniedError(f"Permission denied writing to storage: {dest}") from exc
    except VideoIngestionError:
        raise
    except OSError as exc:
        raise StorageError(f"Atomic storage write failed: {exc}") from exc
    finally:
        if tmp_path is not None and tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass


def ingest_video(
    source_path: str | Path,
    settings: IngestionSettings,
    store: IngestionMetadataStore | None = None,
    original_filename: str | None = None,
) -> IngestedVideoMetadata:
    """Validate, hash, deduplicate, and atomically store an ingested video."""
    path = _validate_source_path(source_path)
    safe_name = sanitize_filename(original_filename or path.name)

    file_size = path.stat().st_size
    if file_size > settings.max_file_size_bytes:
        raise OversizedFileError(
            f"File size {file_size} bytes exceeds maximum {settings.max_file_size_bytes} bytes.",
            {"file_size_bytes": file_size, "max_file_size_bytes": settings.max_file_size_bytes},
        )

    container = _validate_format(path, settings.allowed_formats)
    sha256 = compute_sha256(path)

    if store is not None:
        existing = store.get_by_sha256(sha256)
        if existing is not None:
            raise DuplicateVideoError(
                f"Duplicate video content detected (SHA-256: {sha256}).",
                {"sha256": sha256, "existing_video_id": existing.video_id},
            )

    video_id = f"vid_{uuid.uuid4().hex}"
    dest = _safe_storage_path(Path(settings.storage_dir), video_id, container)
    _atomic_copy_immutable(path, dest, sha256)

    record = IngestedVideoMetadata(
        video_id=video_id,
        original_filename=safe_name,
        container=container,
        file_size_bytes=file_size,
        sha256=sha256,
        ingested_at=datetime.now(timezone.utc),
        validation_status=ValidationStatus.VALIDATED,
        storage_path=str(dest),
    )

    if store is not None:
        store.save(record)

    return record
