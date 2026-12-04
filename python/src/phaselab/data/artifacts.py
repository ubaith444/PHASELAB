"""1.7.5 Centralized Artifact Management with storage abstraction and SHA-256."""

from __future__ import annotations

import hashlib
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Protocol

from phaselab.data.contracts import ArtifactMetadataContract


def compute_sha256(path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Compute SHA-256 hex digest of a file."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(chunk_size):
            h.update(chunk)
    return h.hexdigest()


class StorageBackend(Protocol):
    def exists(self, uri: str) -> bool: ...
    def file_size(self, uri: str) -> int: ...
    def sha256(self, uri: str) -> str: ...


class LocalStorageBackend:
    """Local filesystem storage backend."""

    def exists(self, uri: str) -> bool:
        return Path(uri).exists()

    def file_size(self, uri: str) -> int:
        return Path(uri).stat().st_size

    def sha256(self, uri: str) -> str:
        return compute_sha256(Path(uri))


class ArtifactManager:
    """Registers and verifies immutable processing artifacts."""

    def __init__(self, backend: StorageBackend | None = None) -> None:
        self.backend = backend or LocalStorageBackend()

    def register_artifact(
        self,
        job_id: str,
        artifact_type: str,
        fmt: str,
        storage_uri: str,
        row_count: int | None = None,
        schema_version: str = "1.7.0",
    ) -> ArtifactMetadataContract:
        if not self.backend.exists(storage_uri):
            raise FileNotFoundError(f"Artifact does not exist: {storage_uri}")
        return ArtifactMetadataContract(
            schema_version=schema_version,
            artifact_id=f"art_{uuid.uuid4().hex[:12]}",
            job_id=job_id,
            artifact_type=artifact_type,
            format=fmt,
            storage_uri=str(storage_uri),
            file_size_bytes=self.backend.file_size(storage_uri),
            sha256=self.backend.sha256(storage_uri),
            row_count=row_count,
            created_at=datetime.now(timezone.utc),
        )

    def verify_artifact(self, artifact: ArtifactMetadataContract) -> bool:
        if not self.backend.exists(artifact.storage_uri):
            return False
        return self.backend.sha256(artifact.storage_uri) == artifact.sha256
