"""File integrity utilities using SHA-256."""

from __future__ import annotations

import hashlib
from pathlib import Path

_CHUNK_SIZE = 1024 * 1024  # 1 MiB


def compute_sha256(file_path: str | Path) -> str:
    """Compute the lowercase hex SHA-256 digest of a file."""
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"File not found for SHA-256 computation: {path}")

    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(_CHUNK_SIZE):
            digest.update(chunk)
    return digest.hexdigest()


def verify_sha256(file_path: str | Path, expected_sha256: str) -> bool:
    """Verify that a file's SHA-256 digest matches the expected hex string."""
    normalized = expected_sha256.strip().lower()
    if len(normalized) != 64:
        raise ValueError("expected_sha256 must be a 64-character hex string.")
    actual = compute_sha256(file_path)
    return actual == normalized
