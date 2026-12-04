"""Phase 4.0: Intelligence Readiness, JSONL annotation ingestion, and match-level splits."""

from __future__ import annotations

from collections import defaultdict
from enum import Enum
from pathlib import Path

from pydantic import BaseModel, Field

from phaselab.intelligence.events import EventType


class ReadinessState(str, Enum):
    DEVELOPMENT_READY = "DEVELOPMENT_READY"
    BASELINE_TRAINING_READY = "BASELINE_TRAINING_READY"
    ADVANCED_MODEL_READY = "ADVANCED_MODEL_READY"


class EventAnnotationRecord(BaseModel):
    match_id: str = Field(min_length=1)
    video_id: str = Field(min_length=1)
    event_id: str = Field(min_length=1)
    event_type: EventType
    subtype: str | None = None
    start_ms: float = Field(ge=0.0)
    occurrence_ms: float = Field(ge=0.0)
    end_ms: float = Field(ge=0.0)
    team_id: str | None = None
    player_id: str | None = None
    annotation_source: str = "manual"
    annotator_id: str = Field(min_length=1)
    review_status: str = "PENDING"
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)


class DatasetReadinessReport(BaseModel):
    state: ReadinessState
    total_annotations: int
    reviewed_annotations: int
    unique_matches: int
    class_counts: dict[str, int]
    blockers: list[str] = Field(default_factory=list)


def load_event_annotations_jsonl(path: Path) -> list[EventAnnotationRecord]:
    records: list[EventAnnotationRecord] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(EventAnnotationRecord.model_validate_json(line))
    return records


def assess_dataset_readiness(
    annotations: list[EventAnnotationRecord],
    has_video: bool = True,
) -> DatasetReadinessReport:
    """Determine dataset readiness gate without fabricating thresholds."""
    matches = {a.match_id for a in annotations}
    reviewed = [a for a in annotations if a.review_status == "APPROVED"]
    counts: dict[str, int] = defaultdict(int)
    for a in reviewed:
        counts[a.event_type.value] += 1

    blockers: list[str] = []
    if not has_video:
        blockers.append("missing_source_video")
    if len(matches) < 2:
        blockers.append("insufficient_match_diversity_for_split")
    if len(reviewed) == 0:
        blockers.append("no_reviewed_event_annotations")

    if len(reviewed) > 0 and len(matches) >= 2 and len(counts) >= 3:
        state = ReadinessState.BASELINE_TRAINING_READY
    else:
        state = ReadinessState.DEVELOPMENT_READY

    return DatasetReadinessReport(
        state=state,
        total_annotations=len(annotations),
        reviewed_annotations=len(reviewed),
        unique_matches=len(matches),
        class_counts=dict(counts),
        blockers=blockers,
    )
