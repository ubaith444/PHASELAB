"""Tests for Phase 1.3.7 candidate filtering and confidence policy."""

from __future__ import annotations

import math

from phaselab.core.detection.ball.candidate_policy import (
    ConfidencePolicyConfig,
    filter_and_select_candidates,
)
from phaselab.core.detection.ball.contracts import (
    BallInferenceMetadata,
    BallObservationStatus,
)


def _meta() -> BallInferenceMetadata:
    return BallInferenceMetadata(
        model_name="yolo11n",
        model_version="11.0.0",
        configuration_id="ball_inference_1_3_4",
    )


def test_rejects_malformed_nan_inf_out_of_range_and_out_of_frame() -> None:
    policy = ConfidencePolicyConfig()
    raw = [
        {"candidate_id": "nan_c", "x1": math.nan, "y1": 10, "x2": 30, "y2": 30, "confidence": 0.9},
        {"candidate_id": "inf_c", "x1": 10, "y1": 10, "x2": math.inf, "y2": 30, "confidence": 0.9},
        {"candidate_id": "conf_hi", "x1": 10, "y1": 10, "x2": 30, "y2": 30, "confidence": 1.1},
        {"candidate_id": "geom_bad", "x1": 30, "y1": 10, "x2": 10, "y2": 30, "confidence": 0.9},
        {"candidate_id": "oof", "x1": 1910, "y1": 10, "x2": 1930, "y2": 30, "confidence": 0.9},
        {"candidate_id": "low_c", "x1": 10, "y1": 10, "x2": 30, "y2": 30, "confidence": 0.05},
    ]
    res = filter_and_select_candidates("v1", 0, 0.0, 1920, 1080, raw, _meta(), policy)
    assert res.observation.status == BallObservationStatus.NOT_DETECTED
    assert res.total_candidates == 6
    assert len(res.accepted_candidates) == 0
    reasons = {r.candidate_id: r.reason for r in res.rejected_candidates}
    assert reasons == {
        "nan_c": "non_finite_value",
        "inf_c": "non_finite_value",
        "conf_hi": "confidence_out_of_range",
        "geom_bad": "invalid_bbox_geometry",
        "oof": "out_of_frame_coordinates",
        "low_c": "below_uncertain_threshold",
    }


def test_nms_and_multiple_plausible_candidates_and_determinism() -> None:
    policy = ConfidencePolicyConfig(detected_threshold=0.5, uncertain_threshold=0.2, ambiguous_margin=0.05)
    raw_dup = [
        {"candidate_id": "c1", "x1": 100, "y1": 100, "x2": 120, "y2": 120, "confidence": 0.85},
        {"candidate_id": "c2", "x1": 102, "y1": 102, "x2": 122, "y2": 122, "confidence": 0.80},
    ]
    res1 = filter_and_select_candidates("v1", 1, 0.04, 1920, 1080, raw_dup, _meta(), policy)
    res2 = filter_and_select_candidates("v1", 1, 0.04, 1920, 1080, raw_dup, _meta(), policy)
    assert res1.observation == res2.observation
    assert res1.observation.status == BallObservationStatus.DETECTED
    assert len(res1.accepted_candidates) == 1
    assert res1.rejected_candidates[0].reason == "nms_suppressed"

    # Two distant plausible candidates within ambiguous_margin -> UNCERTAIN
    raw_competing = [
        {"candidate_id": "c1", "x1": 100, "y1": 100, "x2": 120, "y2": 120, "confidence": 0.82},
        {"candidate_id": "c2", "x1": 500, "y1": 500, "x2": 520, "y2": 520, "confidence": 0.80},
    ]
    res_comp = filter_and_select_candidates("v1", 2, 0.08, 1920, 1080, raw_competing, _meta(), policy)
    assert res_comp.observation.status == BallObservationStatus.UNCERTAIN
    assert res_comp.observation.reason == "multiple_plausible_candidates"


def test_empty_and_invalid_frame() -> None:
    policy = ConfidencePolicyConfig()
    res_empty = filter_and_select_candidates("v1", 3, 0.12, 1920, 1080, [], _meta(), policy)
    assert res_empty.observation.status == BallObservationStatus.NOT_DETECTED

    res_inv = filter_and_select_candidates(
        "v1", 4, 0.16, 1920, 1080, [], _meta(), policy, is_corrupted=True, error_reason="decode_fail"
    )
    assert res_inv.observation.status == BallObservationStatus.INVALID_FRAME
    assert res_inv.observation.reason == "decode_fail"
