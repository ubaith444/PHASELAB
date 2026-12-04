"""Phase 10 (10.1-10.10) MLOps, Experiment Registry, Drift Detection, and Rollback tests."""

import numpy as np
import pytest

from phaselab.mlops.drift_monitor import assess_drift
from phaselab.mlops.experiment_registry import ExperimentRegistry, ExperimentStatus
from phaselab.mlops.model_registry import ControlledModelRegistry, ModelStage


def test_phase10_mlops_lifecycle() -> None:
    # 10.9 Experiment Registry
    exp_reg = ExperimentRegistry()
    exp = exp_reg.register("Lab+GMM improves shadow F1", "team_cls", "v2", "ds_v1", "cfg_2")
    exp_reg.conclude(exp.experiment_id, {"macro_f1": 0.78}, ExperimentStatus.ACCEPTED)
    assert exp.status == ExperimentStatus.ACCEPTED

    # 10.2 & 10.10 Controlled Model Registry & Rollback
    m_reg = ControlledModelRegistry()
    m_reg.register_model("yolo11_player", "1.0.0", "a" * 64, "ds_v1")
    m_reg.register_model("yolo11_player", "1.1.0", "b" * 64, "ds_v2")

    with pytest.raises(ValueError, match="passing automated evaluation"):
        m_reg.approve_and_promote("yolo11_player", "1.1.0", "lead_ml", eval_passed=False)

    p1 = m_reg.approve_and_promote("yolo11_player", "1.0.0", "lead_ml", eval_passed=True)
    assert p1.stage == ModelStage.PRODUCTION
    p2 = m_reg.approve_and_promote("yolo11_player", "1.1.0", "lead_ml", eval_passed=True)
    assert p2.stage == ModelStage.PRODUCTION and p1.stage == ModelStage.ARCHIVED

    rolled = m_reg.rollback_production("yolo11_player")
    assert rolled.version == "1.0.0" and rolled.stage == ModelStage.PRODUCTION

    # 10.8 Drift detection
    rng = np.random.default_rng(42)
    base = rng.uniform(0.7, 0.95, size=200)
    shifted = rng.uniform(0.2, 0.5, size=200)
    drift = assess_drift(base, shifted)
    assert drift["input_distribution_drift_detected"] is True
    assert drift["accuracy_degradation_verified"] is False
