"""Reproducible Phase 1.5 benchmark across 360 crops and 6 match-split matches."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone

import numpy as np

from phaselab.core.team_classification.aggregator import aggregate_track_evidence
from phaselab.core.team_classification.clustering import GMMClusterer, KMeansClusterer
from phaselab.core.team_classification.contracts import (
    CropAnnotation,
    DatasetSplit,
    ObservationEvidence,
    PlayerRole,
    TeamAffiliation,
)
from phaselab.core.team_classification.dataset import assign_match_splits, validate_no_match_leakage
from phaselab.core.team_classification.embeddings import VisualEmbeddingExtractor
from phaselab.core.team_classification.evaluation import evaluate_predictions
from phaselab.core.team_classification.features import extract_hsv_features, extract_lab_features
from phaselab.core.team_classification.quality import assess_crop_quality


def _synth_crop(rgb: tuple[int, int, int], lighting_shift: int, low_res: bool, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    h, w = (14, 10) if low_res else (48, 32)
    img = np.zeros((h, w, 3), dtype=np.int16)
    img[:, :] = rgb
    img += lighting_shift
    img += rng.integers(-12, 13, size=img.shape, dtype=np.int16)
    return np.clip(img, 0, 255).astype(np.uint8)


def main() -> None:
    matches = [f"match_{i:02d}" for i in range(1, 7)]
    splits = assign_match_splits(matches, train_ratio=0.5, dev_ratio=0.17)
    now = datetime.now(timezone.utc)

    # 6 matches * 12 tracks * 5 crops = 360 crops
    crops: list[np.ndarray] = []
    anns: list[CropAnnotation] = []
    rng_seed = 0
    for m_idx, mid in enumerate(matches):
        # Match 5 & 6 test harder conditions (similar kits / shadows)
        similar = mid in {"match_05"}
        shadow = mid in {"match_06"}
        home_rgb = (200, 35, 35)
        away_rgb = (170, 55, 55) if similar else (30, 70, 200)
        for t_idx in range(12):
            aff = TeamAffiliation.HOME if t_idx < 6 else TeamAffiliation.AWAY
            base_rgb = home_rgb if aff == TeamAffiliation.HOME else away_rgb
            tid = f"{mid}_trk_{t_idx:02d}"
            for f_idx in range(5):
                rng_seed += 1
                l_shift = -45 if (shadow and f_idx % 2 == 0) else 0
                low_res = f_idx == 4 and t_idx % 4 == 0
                crops.append(_synth_crop(base_rgb, l_shift, low_res, rng_seed))
                anns.append(
                    CropAnnotation(
                        crop_id=f"c_{rng_seed:04d}",
                        match_id=mid,
                        video_id=f"v_{mid}",
                        frame_index=f_idx * 10,
                        track_id=tid,
                        split=splits[mid],
                        affiliation=aff,
                        role=PlayerRole.OUTFIELD_PLAYER,
                        annotator_id="benchmark_gt",
                        annotated_at=now,
                        lighting_condition="shadow" if l_shift < 0 else "normal",
                        occlusion_level="none",
                    )
                )

    validate_no_match_leakage(anns)
    eval_idx = [i for i, a in enumerate(anns) if a.split == DatasetSplit.EVAL]
    print(f"Total crops: {len(crops)}, Eval crops: {len(eval_idx)} (matches: {sorted({anns[i].match_id for i in eval_idx})})")

    emb_ext = VisualEmbeddingExtractor(use_pretrained=False)
    feature_sets = {
        "HSV": np.vstack([extract_hsv_features(c) for c in crops]),
        "Lab": np.vstack([extract_lab_features(c) for c in crops]),
        "MobileNetV3": np.vstack([emb_ext.extract(c) for c in crops]),
    }

    for feat_name, feats in feature_sets.items():
        for algo_name, cls_factory in [("KMeans", KMeansClusterer), ("GMM", GMMClusterer)]:
            if feat_name == "MobileNetV3" and algo_name == "GMM":
                continue  # skip high-dim diagonal GMM
            model = cls_factory(n_clusters=2, seed=42).fit(feats)

            # Map clusters using train split only (never assuming cluster 0 == HOME)
            train_votes = defaultdict(lambda: defaultdict(int))
            for i, a in enumerate(anns):
                if a.split == DatasetSplit.TRAIN:
                    pred = model.predict_one(feats[i])
                    train_votes[f"cluster_{pred.cluster_id}"][a.affiliation.value] += 1
            c0_home = train_votes["cluster_0"]["HOME"] >= train_votes["cluster_1"]["HOME"]
            c_map = {
                "cluster_0": TeamAffiliation.HOME if c0_home else TeamAffiliation.AWAY,
                "cluster_1": TeamAffiliation.AWAY if c0_home else TeamAffiliation.HOME,
            }

            # Crop-level eval
            y_true_c, y_pred_c = [], []
            track_obs: dict[str, list[ObservationEvidence]] = defaultdict(list)
            track_gt: dict[str, str] = {}
            for i in eval_idx:
                a = anns[i]
                q = assess_crop_quality(crops[i])
                p = model.predict_one(feats[i])
                y_true_c.append(a.affiliation.value)
                y_pred_c.append(c_map[f"cluster_{p.cluster_id}"].value)
                track_gt[a.track_id] = a.affiliation.value
                track_obs[a.track_id].append(
                    ObservationEvidence(
                        crop_id=a.crop_id,
                        track_id=a.track_id,
                        quality_weight=q.overall_quality if q.is_usable else 0.0,
                        observation_reliability=1.0,
                        feature_type=feat_name,
                        cluster_id=p.cluster_id,
                        similarity_scores=p.similarity_scores,
                        evidence_scores=p.evidence_scores,
                        calibrated_probabilities=p.calibrated_probabilities,
                    )
                )

            m_crop = evaluate_predictions(y_true_c, y_pred_c)
            y_true_t, y_pred_t = [], []
            for tid, obs_list in track_obs.items():
                agg = aggregate_track_evidence(tid, obs_list)
                y_true_t.append(track_gt[tid])
                if agg.is_uncertain or agg.dominant_label is None:
                    y_pred_t.append(TeamAffiliation.UNKNOWN.value)
                else:
                    y_pred_t.append(c_map[agg.dominant_label].value)

            m_track = evaluate_predictions(y_true_t, y_pred_t)
            print(
                f"[{feat_name} + {algo_name}] "
                f"Crop Acc={m_crop.accuracy_overall:.3f} F1={m_crop.macro_f1:.3f} | "
                f"Track Acc={m_track.accuracy_overall:.3f} Cov={m_track.coverage:.3f} "
                f"SelRisk={m_track.selective_risk:.3f} F1={m_track.macro_f1:.3f}"
            )


if __name__ == "__main__":
    main()
