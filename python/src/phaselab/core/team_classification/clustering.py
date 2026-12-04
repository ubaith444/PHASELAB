"""1.5.5 Clustering Baselines: deterministic NumPy K-Means and GMM."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class ClusterPrediction:
    """Separated similarity, evidence, and calibrated probability outputs."""

    cluster_id: int
    similarity_scores: dict[str, float]
    evidence_scores: dict[str, float]
    calibrated_probabilities: dict[str, float]


def _softmax(logits: np.ndarray, temperature: float = 1.0) -> np.ndarray:
    scaled = logits / max(temperature, 1e-6)
    shifted = scaled - np.max(scaled)
    exp_v = np.exp(shifted)
    return exp_v / np.sum(exp_v)


class KMeansClusterer:
    """Deterministic K-Means (K=2 default) with cosine similarity & soft probabilities."""

    def __init__(self, n_clusters: int = 2, max_iter: int = 50, seed: int = 42) -> None:
        self.n_clusters = n_clusters
        self.max_iter = max_iter
        self.seed = seed
        self.centroids: np.ndarray | None = None

    def fit(self, features: np.ndarray) -> KMeansClusterer:
        if len(features) < self.n_clusters:
            raise ValueError("Need at least n_clusters samples to fit KMeansClusterer")
        rng = np.random.default_rng(self.seed)
        indices = rng.choice(len(features), size=self.n_clusters, replace=False)
        centroids = features[indices].astype(np.float64).copy()

        for _ in range(self.max_iter):
            dists = np.linalg.norm(features[:, None, :] - centroids[None, :, :], axis=2)
            labels = np.argmin(dists, axis=1)
            new_centroids = np.zeros_like(centroids)
            for k in range(self.n_clusters):
                members = features[labels == k]
                new_centroids[k] = members.mean(axis=0) if len(members) > 0 else centroids[k]
            if np.allclose(centroids, new_centroids, atol=1e-6):
                centroids = new_centroids
                break
            centroids = new_centroids

        self.centroids = centroids
        return self

    def predict_one(self, feature: np.ndarray, temperature: float = 0.25) -> ClusterPrediction:
        if self.centroids is None:
            raise RuntimeError("KMeansClusterer must be fitted before predict_one")
        f = feature.astype(np.float64)
        f_norm = np.linalg.norm(f) + 1e-8
        c_norms = np.linalg.norm(self.centroids, axis=1) + 1e-8
        cos_sims = (self.centroids @ f) / (c_norms * f_norm)
        dists = np.linalg.norm(self.centroids - f[None, :], axis=1)
        evidences = -dists
        probs = _softmax(cos_sims, temperature=temperature)
        best_k = int(np.argmax(probs))

        return ClusterPrediction(
            cluster_id=best_k,
            similarity_scores={f"cluster_{k}": float(cos_sims[k]) for k in range(self.n_clusters)},
            evidence_scores={f"cluster_{k}": float(evidences[k]) for k in range(self.n_clusters)},
            calibrated_probabilities={f"cluster_{k}": float(probs[k]) for k in range(self.n_clusters)},
        )


class GMMClusterer:
    """Deterministic diagonal-covariance Gaussian Mixture Model."""

    def __init__(self, n_clusters: int = 2, max_iter: int = 50, reg_covar: float = 1e-4, seed: int = 42) -> None:
        self.n_clusters = n_clusters
        self.max_iter = max_iter
        self.reg_covar = reg_covar
        self.seed = seed
        self.means: np.ndarray | None = None
        self.vars: np.ndarray | None = None
        self.weights: np.ndarray | None = None

    def _log_gaussian(self, X: np.ndarray, mean: np.ndarray, var: np.ndarray) -> np.ndarray:
        d = X.shape[1]
        log_det = np.sum(np.log(var + self.reg_covar))
        quad = np.sum(((X - mean) ** 2) / (var + self.reg_covar), axis=1)
        return -0.5 * (d * np.log(2.0 * np.pi) + log_det + quad)

    def fit(self, features: np.ndarray) -> GMMClusterer:
        if len(features) < self.n_clusters:
            raise ValueError("Need at least n_clusters samples to fit GMMClusterer")
        X = features.astype(np.float64)
        km = KMeansClusterer(n_clusters=self.n_clusters, max_iter=20, seed=self.seed).fit(X)
        assert km.centroids is not None
        means = km.centroids.copy()
        vars_ = np.ones_like(means) * 0.1
        weights = np.full(self.n_clusters, 1.0 / self.n_clusters)

        for _ in range(self.max_iter):
            log_probs = np.column_stack([
                np.log(weights[k] + 1e-8) + self._log_gaussian(X, means[k], vars_[k])
                for k in range(self.n_clusters)
            ])
            max_lp = np.max(log_probs, axis=1, keepdims=True)
            resp = np.exp(log_probs - max_lp)
            resp /= np.sum(resp, axis=1, keepdims=True)

            nk = np.sum(resp, axis=0) + 1e-8
            weights = nk / len(X)
            for k in range(self.n_clusters):
                means[k] = (resp[:, k : k + 1] * X).sum(axis=0) / nk[k]
                diff = X - means[k]
                vars_[k] = (resp[:, k : k + 1] * (diff ** 2)).sum(axis=0) / nk[k] + self.reg_covar

        self.means = means
        self.vars = vars_
        self.weights = weights
        return self

    def predict_one(self, feature: np.ndarray) -> ClusterPrediction:
        if self.means is None or self.vars is None or self.weights is None:
            raise RuntimeError("GMMClusterer must be fitted before predict_one")
        x = feature.astype(np.float64)[None, :]
        log_probs = np.array([
            float(np.log(self.weights[k] + 1e-8) + self._log_gaussian(x, self.means[k], self.vars[k])[0])
            for k in range(self.n_clusters)
        ])
        probs = _softmax(log_probs, temperature=1.0)
        f_norm = np.linalg.norm(feature) + 1e-8
        m_norms = np.linalg.norm(self.means, axis=1) + 1e-8
        cos_sims = (self.means @ feature) / (m_norms * f_norm)
        best_k = int(np.argmax(probs))

        return ClusterPrediction(
            cluster_id=best_k,
            similarity_scores={f"cluster_{k}": float(cos_sims[k]) for k in range(self.n_clusters)},
            evidence_scores={f"cluster_{k}": float(log_probs[k]) for k in range(self.n_clusters)},
            calibrated_probabilities={f"cluster_{k}": float(probs[k]) for k in range(self.n_clusters)},
        )
