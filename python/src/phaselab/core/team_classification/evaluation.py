"""1.5.10 Evaluation Metrics: accuracy, macro P/R/F1, confusion matrix, coverage, selective risk."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass


@dataclass
class ClassificationMetrics:
    """Comprehensive evaluation metrics including selective prediction."""

    total_samples: int
    coverage: float
    unknown_rate: float
    selective_risk: float
    accuracy_overall: float
    accuracy_on_covered: float
    macro_precision: float
    macro_recall: float
    macro_f1: float
    confusion_matrix: dict[str, dict[str, int]]


def evaluate_predictions(
    y_true: list[str],
    y_pred: list[str],
    unknown_label: str = "UNKNOWN",
) -> ClassificationMetrics:
    """Compute classification and selective-prediction metrics."""
    if len(y_true) != len(y_pred):
        raise ValueError("y_true and y_pred must have the same length")
    n = len(y_true)
    if n == 0:
        raise ValueError("Cannot evaluate empty prediction list")

    labels = sorted(set(y_true) | set(y_pred))
    cm: dict[str, dict[str, int]] = {t: {p: 0 for p in labels} for t in labels}
    for t, p in zip(y_true, y_pred):
        cm[t][p] += 1

    unknown_count = sum(1 for p in y_pred if p == unknown_label)
    covered_pairs = [(t, p) for t, p in zip(y_true, y_pred) if p != unknown_label]
    covered_n = len(covered_pairs)

    coverage = covered_n / n
    unknown_rate = unknown_count / n
    acc_overall = sum(1 for t, p in zip(y_true, y_pred) if t == p) / n
    acc_covered = (
        sum(1 for t, p in covered_pairs if t == p) / covered_n if covered_n > 0 else 0.0
    )
    selective_risk = 1.0 - acc_covered if covered_n > 0 else 0.0

    eval_labels = sorted(set(y_true) - {unknown_label})
    precisions, recalls, f1s = [], [], []
    for lbl in eval_labels:
        tp = cm[lbl][lbl]
        fp = sum(cm[other][lbl] for other in labels if other != lbl)
        fn = sum(cm[lbl][other] for other in labels if other != lbl)
        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
        precisions.append(prec)
        recalls.append(rec)
        f1s.append(f1)

    macro_p = sum(precisions) / len(precisions) if precisions else 0.0
    macro_r = sum(recalls) / len(recalls) if recalls else 0.0
    macro_f1 = sum(f1s) / len(f1s) if f1s else 0.0

    return ClassificationMetrics(
        total_samples=n,
        coverage=coverage,
        unknown_rate=unknown_rate,
        selective_risk=selective_risk,
        accuracy_overall=acc_overall,
        accuracy_on_covered=acc_covered,
        macro_precision=macro_p,
        macro_recall=macro_r,
        macro_f1=macro_f1,
        confusion_matrix=cm,
    )
