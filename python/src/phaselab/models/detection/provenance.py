"""Provenance builder for reproducible detection records."""

from __future__ import annotations

import importlib.metadata
import subprocess
from functools import lru_cache

from phaselab.models.detection.config import DetectionSettings
from phaselab.models.detection.loader import LoadedModel
from phaselab.models.detection.schemas import ModelProvenance


@lru_cache(maxsize=1)
def get_git_commit() -> str | None:
    """Return current HEAD commit hash if git is available, else None."""
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=2,
        )
        return out.strip() or None
    except Exception:
        return None


@lru_cache(maxsize=1)
def get_framework_versions() -> dict[str, str]:
    """Collect installed versions of core ML/CV dependencies."""
    versions: dict[str, str] = {}
    for pkg in ("phaselab", "ultralytics", "torch", "numpy", "opencv-python-headless", "pydantic"):
        try:
            versions[pkg] = importlib.metadata.version(pkg)
        except importlib.metadata.PackageNotFoundError:
            continue
    return versions


def build_provenance(
    *,
    loaded_model: LoadedModel,
    settings: DetectionSettings,
    preprocessing_config: dict | None = None,
    source_video_id: str,
    frame_index: int,
    original_width: int,
    original_height: int,
    inference_width: int = 640,
    inference_height: int = 640,
    run_id: str,
) -> ModelProvenance:
    """Construct a ModelProvenance record for a single frame's detections."""
    versions = get_framework_versions()
    return ModelProvenance(
        model_name=loaded_model.model_name,
        model_version=f"ultralytics-{versions.get('ultralytics', 'unknown')}",
        weight_sha256=loaded_model.weight_sha256,
        framework_versions=versions,
        inference_config=settings.model_dump(),
        preprocessing_config=preprocessing_config or {},
        source_video_id=source_video_id,
        frame_index=frame_index,
        original_width=original_width,
        original_height=original_height,
        inference_width=inference_width,
        inference_height=inference_height,
        run_id=run_id,
        git_commit=get_git_commit(),
    )
