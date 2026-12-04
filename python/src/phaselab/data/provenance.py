"""1.7.4 Processing Provenance capture."""

from __future__ import annotations

import platform
import subprocess
import sys
from datetime import datetime, timezone
from typing import Any

from phaselab.data.contracts import ProvenanceMetadataContract


def _get_git_commit() -> str:
    try:
        out = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], stderr=subprocess.DEVNULL)
        return out.decode("utf-8").strip() or "unknown"
    except Exception:
        return "unknown"


def build_provenance(
    job_id: str,
    video_id: str,
    video_sha256: str,
    model_name: str,
    model_version: str,
    model_weights_sha256: str,
    match_id: str | None = None,
    dataset_version: str | None = None,
    annotation_version: str | None = None,
    tracker_config: dict[str, Any] | None = None,
    classifier_config: dict[str, Any] | None = None,
    parameters: dict[str, Any] | None = None,
    seed: int | None = None,
    device: str = "cpu",
    status: str = "RUNNING",
) -> ProvenanceMetadataContract:
    """Capture immutable runtime provenance for a processing job."""
    deps: dict[str, str] = {}
    for pkg in ("numpy", "pydantic", "pyarrow", "sqlalchemy", "torch"):
        try:
            mod = __import__(pkg)
            deps[pkg] = getattr(mod, "__version__", "unknown")
        except ImportError:
            pass

    return ProvenanceMetadataContract(
        job_id=job_id,
        video_id=video_id,
        video_sha256=video_sha256,
        match_id=match_id,
        dataset_version=dataset_version,
        annotation_version=annotation_version,
        model_name=model_name,
        model_version=model_version,
        model_weights_sha256=model_weights_sha256,
        tracker_config=tracker_config or {},
        classifier_config=classifier_config or {},
        git_commit=_get_git_commit(),
        python_version=sys.version.split()[0],
        dependency_versions=deps,
        parameters=parameters or {},
        seed=seed,
        device=f"{device} ({platform.machine()})",
        started_at=datetime.now(timezone.utc),
        status=status,
    )
