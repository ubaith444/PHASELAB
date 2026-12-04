"""Phase 6.1-6.2: End-to-end pipeline contract, timestamp, and artifact integrity validator."""

from __future__ import annotations

from dataclasses import dataclass, field

from phaselab.data.artifacts import ArtifactManager
from phaselab.data.contracts import ArtifactMetadataContract, FrameRecordContract
from phaselab.data.validation import validate_frame_ordering


@dataclass
class PipelineValidationResult:
    passed: bool
    frames_checked: int
    artifacts_verified: int
    errors: list[str] = field(default_factory=list)


def validate_pipeline_outputs(
    frames: list[FrameRecordContract],
    artifacts: list[ArtifactMetadataContract],
    manager: ArtifactManager | None = None,
) -> PipelineValidationResult:
    errors: list[str] = []
    try:
        validate_frame_ordering(frames)
    except ValueError as exc:
        errors.append(f"frame_ordering: {exc}")

    mgr = manager or ArtifactManager()
    verified = 0
    for art in artifacts:
        if mgr.verify_artifact(art):
            verified += 1
        else:
            errors.append(f"artifact_checksum_failed: {art.artifact_id}")

    return PipelineValidationResult(
        passed=len(errors) == 0,
        frames_checked=len(frames),
        artifacts_verified=verified,
        errors=errors,
    )
