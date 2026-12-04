"""Unit tests for Phase 1.3.4 Ball Detector Training Pipeline."""

from __future__ import annotations

from pathlib import Path

import pytest

from phaselab.models.ball_detection import BallTrainingConfig, train_ball_detector


class _MockTrainBackend:
    def __init__(self) -> None:
        self.called_with: dict | None = None

    def train(self, **kwargs) -> None:
        self.called_with = kwargs


def test_train_ball_detector_invokes_backend(tmp_path: Path) -> None:
    data_yaml = tmp_path / "data.yaml"
    data_yaml.write_text("nc: 1\nnames:\n  0: football\n", encoding="utf-8")

    backend = _MockTrainBackend()
    cfg = BallTrainingConfig(
        experiment_name="ft_test",
        data_yaml_path=str(data_yaml),
        epochs=10,
        seed=123,
        project_dir=str(tmp_path / "runs"),
    )
    res = train_ball_detector(cfg, model_backend=backend)
    assert backend.called_with is not None
    assert backend.called_with["epochs"] == 10
    assert backend.called_with["seed"] == 123
    assert res.best_weights_path.endswith("best.pt")


def test_train_ball_detector_missing_data_yaml(tmp_path: Path) -> None:
    cfg = BallTrainingConfig(data_yaml_path=str(tmp_path / "missing.yaml"))
    with pytest.raises(FileNotFoundError):
        train_ball_detector(cfg, model_backend=_MockTrainBackend())
