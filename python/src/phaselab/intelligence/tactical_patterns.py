"""Phase 4.3: Tactical Pattern Identification with epistemic status."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class EpistemicStatus(str, Enum):
    OBSERVED = "OBSERVED"
    ESTIMATED = "ESTIMATED"
    INFERRED = "INFERRED"
    UNAVAILABLE = "UNAVAILABLE"


class TacticalPatternFinding(BaseModel):
    pattern_name: str
    epistemic_status: EpistemicStatus
    confidence: float = Field(ge=0.0, le=1.0)
    supporting_evidence: dict[str, float] = Field(default_factory=dict)
    description: str


def identify_pressing_pattern(
    defensive_line_x_m: float | None,
    team_length_m: float | None,
    attacking_right: bool = True,
) -> TacticalPatternFinding:
    """Identify high pressing vs low block with explicit INFERRED/UNAVAILABLE status."""
    if defensive_line_x_m is None or team_length_m is None:
        return TacticalPatternFinding(
            pattern_name="PRESSING_HEIGHT",
            epistemic_status=EpistemicStatus.UNAVAILABLE,
            confidence=0.0,
            description="Insufficient calibrated team shape observations.",
        )

    high_line = defensive_line_x_m >= 42.0 if attacking_right else defensive_line_x_m <= 63.0
    if high_line and team_length_m <= 38.0:
        return TacticalPatternFinding(
            pattern_name="HIGH_PRESSING",
            epistemic_status=EpistemicStatus.INFERRED,
            confidence=0.75,
            supporting_evidence={"defensive_line_x_m": defensive_line_x_m, "team_length_m": team_length_m},
            description="Inferred high-pressing compact block from elevated defensive line.",
        )
    return TacticalPatternFinding(
        pattern_name="MID_OR_LOW_BLOCK",
        epistemic_status=EpistemicStatus.INFERRED,
        confidence=0.70,
        supporting_evidence={"defensive_line_x_m": defensive_line_x_m, "team_length_m": team_length_m},
        description="Inferred mid/low block from deeper defensive line.",
    )
