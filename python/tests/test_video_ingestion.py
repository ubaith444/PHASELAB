"""Unit, integration, and security tests for Phase 1.1.1 video ingestion."""

from __future__ import annotations

import os
import stat
from pathlib import Path

import pytest

from phaselab.config.settings import IngestionSettings
from phaselab.video.ingestion import (
    DuplicateVideoError,
    InMemoryIngestionStore,
    InvalidFileError,
    OversizedFileError,
    PermissionDeniedError,
    StorageError,
    UnsafePathError,
    UnsupportedFormatError,
    ValidationStatus,
    detect_container_from_header,
    ingest_video,
    sanitize_filename,
)

MP4_HEADER = b"\x00\x00\x00\x18ftypisom\x00\x00\x02\x00isomiso2avc1mp41"
MOV_HEADER = b"\x00\x00\x00\x14ftypqt  \x00\x00\x02\x00qt  "
MKV_HEADER = b"\x1a\x45\xdf\xa3\x9f\x42\x86\x81\x01\x42\xf7\x81\x01"
AVI_HEADER = b"RIFF\x24\x00\x00\x00AVI LIST\x00\x00\x00\x00"


def _make_settings(tmp_path: Path, **overrides) -> IngestionSettings:
    defaults = {
        "allowed_formats": ("mp4", "mov", "mkv", "avi"),
        "max_file_size_bytes": 1024 * 1024,
        "storage_dir": str(tmp_path / "storage"),
    }
    defaults.update(overrides)
    return IngestionSettings(**defaults)


@pytest.mark.parametrize(
    ("ext", "header", "expected"),
    [
        ("mp4", MP4_HEADER, "mp4"),
        ("mov", MOV_HEADER, "mov"),
        ("mkv", MKV_HEADER, "mkv"),
        ("avi", AVI_HEADER, "avi"),
    ],
)
def test_ingest_valid_supported_formats(tmp_path: Path, ext: str, header: bytes, expected: str) -> None:
    src = tmp_path / f"match_clip.{ext}"
    src.write_bytes(header + b"\x00" * 128)
    settings = _make_settings(tmp_path)
    store = InMemoryIngestionStore()

    record = ingest_video(src, settings, store=store)

    assert record.container == expected
    assert record.original_filename == f"match_clip.{ext}"
    assert record.validation_status == ValidationStatus.VALIDATED
    assert record.file_size_bytes == src.stat().st_size
    assert len(record.sha256) == 64
    dest = Path(record.storage_path)
    assert dest.is_file()
    assert dest.read_bytes() == src.read_bytes()
    # Stored file must be read-only (immutable)
    assert not (dest.stat().st_mode & stat.S_IWUSR)
    # Original file remains intact
    assert src.is_file()


def test_ingest_missing_file(tmp_path: Path) -> None:
    settings = _make_settings(tmp_path)
    with pytest.raises(InvalidFileError):
        ingest_video(tmp_path / "missing.mp4", settings)


def test_ingest_directory_rejected(tmp_path: Path) -> None:
    folder = tmp_path / "not_a_file.mp4"
    folder.mkdir()
    settings = _make_settings(tmp_path)
    with pytest.raises(InvalidFileError):
        ingest_video(folder, settings)


def test_ingest_empty_file_rejected(tmp_path: Path) -> None:
    src = tmp_path / "empty.mp4"
    src.write_bytes(b"")
    settings = _make_settings(tmp_path)
    with pytest.raises(InvalidFileError):
        ingest_video(src, settings)


def test_ingest_incorrect_extension_rejected(tmp_path: Path) -> None:
    src = tmp_path / "spoofed.avi"
    src.write_bytes(MP4_HEADER + b"\x00" * 64)
    settings = _make_settings(tmp_path)
    with pytest.raises(UnsupportedFormatError):
        ingest_video(src, settings)


def test_ingest_unsupported_format_rejected(tmp_path: Path) -> None:
    src = tmp_path / "script.mp4"
    src.write_bytes(b"#!/bin/bash\nrm -rf /\n")
    settings = _make_settings(tmp_path)
    with pytest.raises(UnsupportedFormatError):
        ingest_video(src, settings)


def test_ingest_disallowed_configured_format_rejected(tmp_path: Path) -> None:
    src = tmp_path / "clip.avi"
    src.write_bytes(AVI_HEADER + b"\x00" * 64)
    settings = _make_settings(tmp_path, allowed_formats=("mp4", "mov"))
    with pytest.raises(UnsupportedFormatError):
        ingest_video(src, settings)


def test_ingest_oversized_file_rejected(tmp_path: Path) -> None:
    src = tmp_path / "large.mp4"
    src.write_bytes(MP4_HEADER + b"\x00" * 512)
    settings = _make_settings(tmp_path, max_file_size_bytes=100)
    with pytest.raises(OversizedFileError):
        ingest_video(src, settings)


def test_ingest_duplicate_hash_rejected(tmp_path: Path) -> None:
    src1 = tmp_path / "first.mp4"
    src2 = tmp_path / "second.mp4"
    payload = MP4_HEADER + b"identical_content"
    src1.write_bytes(payload)
    src2.write_bytes(payload)

    settings = _make_settings(tmp_path)
    store = InMemoryIngestionStore()
    ingest_video(src1, settings, store=store)

    with pytest.raises(DuplicateVideoError):
        ingest_video(src2, settings, store=store)


@pytest.mark.parametrize(
    "bad_name",
    [
        "",
        "clip\x00.mp4",
        "../../etc/passwd",
        "../evil.mp4",
        "...",
    ],
)
def test_sanitize_filename_rejects_malicious_inputs(bad_name: str) -> None:
    with pytest.raises(UnsafePathError):
        sanitize_filename(bad_name)


def test_ingest_path_traversal_rejected(tmp_path: Path) -> None:
    settings = _make_settings(tmp_path)
    with pytest.raises(UnsafePathError):
        ingest_video(tmp_path / ".." / "evil.mp4", settings)


def test_ingest_interrupted_write_cleans_temp_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    src = tmp_path / "clip.mp4"
    src.write_bytes(MP4_HEADER + b"\x00" * 64)
    settings = _make_settings(tmp_path)

    def _boom(*args, **kwargs):
        raise OSError("Simulated disk failure during replace")

    monkeypatch.setattr(os, "replace", _boom)

    with pytest.raises(StorageError):
        ingest_video(src, settings)

    storage_root = Path(settings.storage_dir)
    leftover = list(storage_root.rglob("*.tmp")) if storage_root.exists() else []
    assert leftover == []


def test_ingest_storage_permission_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    src = tmp_path / "clip.mp4"
    src.write_bytes(MP4_HEADER + b"\x00" * 64)
    settings = _make_settings(tmp_path)

    def _deny(*args, **kwargs):
        raise PermissionError("Read-only filesystem")

    monkeypatch.setattr(os, "replace", _deny)

    with pytest.raises(PermissionDeniedError):
        ingest_video(src, settings)


def test_detect_container_from_header_unknown() -> None:
    assert detect_container_from_header(b"not a video") is None
