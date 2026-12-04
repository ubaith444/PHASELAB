"""PHASELAB Phase 1.7: Data contracts, Parquet storage, provenance, and integrity."""

from phaselab.data.artifacts import ArtifactManager, LocalStorageBackend, compute_sha256
from phaselab.data.contracts import (
    ArtifactMetadataContract,
    BallDetectionContract,
    EvaluationResultContract,
    FrameRecordContract,
    PlayerDetectionContract,
    ProcessingJobContract,
    ProvenanceMetadataContract,
    TeamClassificationContract,
    TrackingObservationContract,
    VideoMetadataContract,
)
from phaselab.data.exporter import (
    export_and_verify_parquet,
    export_annotated_mp4,
    export_csv,
    export_json_manifest,
)
from phaselab.data.parquet_store import read_contracts_parquet, write_contracts_parquet
from phaselab.data.provenance import build_provenance

__all__ = [
    "ArtifactManager",
    "ArtifactMetadataContract",
    "BallDetectionContract",
    "EvaluationResultContract",
    "FrameRecordContract",
    "LocalStorageBackend",
    "PlayerDetectionContract",
    "ProcessingJobContract",
    "ProvenanceMetadataContract",
    "TeamClassificationContract",
    "TrackingObservationContract",
    "VideoMetadataContract",
    "build_provenance",
    "compute_sha256",
    "export_and_verify_parquet",
    "export_annotated_mp4",
    "export_csv",
    "export_json_manifest",
    "read_contracts_parquet",
    "write_contracts_parquet",
]
