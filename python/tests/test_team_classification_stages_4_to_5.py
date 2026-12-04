"""Unit tests for 1.5.4 HSV/Lab Features and 1.5.5 K-Means/GMM/Embeddings."""

import numpy as np

from phaselab.core.team_classification.clustering import GMMClusterer, KMeansClusterer
from phaselab.core.team_classification.embeddings import VisualEmbeddingExtractor
from phaselab.core.team_classification.features import extract_hsv_features, extract_lab_features


def _make_jersey_crop(rgb: tuple[int, int, int], seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    img = np.zeros((48, 32, 3), dtype=np.uint8)
    img[:, :] = rgb
    noise = rng.integers(-10, 11, size=img.shape, dtype=np.int16)
    return np.clip(img.astype(np.int16) + noise, 0, 255).astype(np.uint8)


def test_hsv_and_lab_feature_extraction() -> None:
    red = _make_jersey_crop((200, 30, 30), seed=1)
    blue = _make_jersey_crop((30, 60, 210), seed=2)

    hsv_r = extract_hsv_features(red)
    hsv_b = extract_hsv_features(blue)
    assert hsv_r.shape == hsv_b.shape
    assert np.isclose(np.linalg.norm(hsv_r), 1.0, atol=1e-4)
    assert float(np.dot(hsv_r, hsv_b)) < 0.5

    lab_r = extract_lab_features(red)
    lab_b = extract_lab_features(blue)
    assert lab_r.shape == lab_b.shape
    assert float(np.dot(lab_r, lab_b)) < 0.7


def test_kmeans_and_gmm_clustering_separates_two_kits() -> None:
    reds = [_make_jersey_crop((200, 30, 30), seed=i) for i in range(10)]
    blues = [_make_jersey_crop((30, 60, 210), seed=100 + i) for i in range(10)]
    feats = np.vstack([extract_hsv_features(c) for c in reds + blues])

    km = KMeansClusterer(n_clusters=2, seed=42).fit(feats)
    pred_r = km.predict_one(feats[0])
    pred_b = km.predict_one(feats[10])
    assert pred_r.cluster_id != pred_b.cluster_id
    assert abs(sum(pred_r.calibrated_probabilities.values()) - 1.0) < 1e-5

    gmm = GMMClusterer(n_clusters=2, seed=42).fit(feats)
    g_r = gmm.predict_one(feats[0])
    g_b = gmm.predict_one(feats[10])
    assert g_r.cluster_id != g_b.cluster_id
    assert abs(sum(g_r.calibrated_probabilities.values()) - 1.0) < 1e-5


def test_visual_embedding_extractor() -> None:
    extractor = VisualEmbeddingExtractor(use_pretrained=False)
    crop = _make_jersey_crop((200, 30, 30), seed=1)
    emb = extractor.extract(crop)
    assert emb.ndim == 1
    assert emb.shape[0] == 576
    assert np.isclose(np.linalg.norm(emb), 1.0, atol=1e-4)
