"""
Weak Supervision Layer
-----------------------
Generates pseudo-labels for supervised learning without manual labeling.
Labels are derived entirely from anomaly score percentiles — no hardcoded labels.
Top X% most anomalous → high_risk (1), bottom Y% → low_risk (0).
X and Y are percentile-based and configurable.
"""

import numpy as np
import pandas as pd
from typing import Tuple


# Percentile boundaries for pseudo-labeling (NOT score thresholds)
HIGH_RISK_PERCENTILE = 90   # top 10% most anomalous → high_risk
LOW_RISK_PERCENTILE  = 40   # bottom 40% most normal → low_risk
# The middle 50% is ambiguous and excluded from training


def generate_pseudo_labels(
    sessions: pd.DataFrame,
    high_risk_pct: float = HIGH_RISK_PERCENTILE,
    low_risk_pct: float  = LOW_RISK_PERCENTILE,
) -> pd.DataFrame:
    """
    Generate pseudo-labels based on anomaly score percentile ranks.

    Labels:
        1  → high_risk  (top high_risk_pct% of anomaly scores)
        0  → low_risk   (bottom low_risk_pct% of anomaly scores)
        -1 → unlabeled  (middle band, excluded from supervised training)

    Parameters
    ----------
    sessions         : DataFrame with 'raw_anomaly_score' column
    high_risk_pct    : Percentile rank above which sessions are labeled high_risk
    low_risk_pct     : Percentile rank below which sessions are labeled low_risk
    """
    scores = sessions["raw_anomaly_score"].values

    high_cutoff = np.percentile(scores, high_risk_pct)
    low_cutoff  = np.percentile(scores, low_risk_pct)

    labels = np.full(len(scores), -1, dtype=int)
    labels[scores >= high_cutoff] = 1
    labels[scores <= low_cutoff]  = 0

    sessions = sessions.copy()
    sessions["pseudo_label"]         = labels
    sessions["pseudo_label_quality"] = _compute_label_confidence(scores, high_cutoff, low_cutoff)
    return sessions


def _compute_label_confidence(
    scores: np.ndarray,
    high_cutoff: float,
    low_cutoff: float,
) -> np.ndarray:
    """
    Confidence of the pseudo-label = how far the score is from the decision boundary.
    Normalised to [0, 1].
    """
    score_range = high_cutoff - low_cutoff + 1e-10
    confidence  = np.zeros(len(scores))

    high_mask = scores >= high_cutoff
    low_mask  = scores <= low_cutoff

    confidence[high_mask] = (scores[high_mask] - high_cutoff) / (scores.max() - high_cutoff + 1e-10)
    confidence[low_mask]  = (low_cutoff - scores[low_mask])   / (low_cutoff - scores.min()  + 1e-10)

    return np.clip(confidence, 0, 1)


def get_labeled_training_set(
    sessions: pd.DataFrame,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Split pseudo-labeled sessions into labeled training set (label != -1)
    and unlabeled set.
    """
    labeled   = sessions[sessions["pseudo_label"] != -1].copy()
    unlabeled = sessions[sessions["pseudo_label"] == -1].copy()
    return labeled, unlabeled


def get_label_distribution(sessions: pd.DataFrame) -> dict:
    """Returns label counts for monitoring."""
    if "pseudo_label" not in sessions.columns:
        return {}
    counts = sessions["pseudo_label"].value_counts().to_dict()
    return {
        "high_risk":  int(counts.get(1,  0)),
        "low_risk":   int(counts.get(0,  0)),
        "unlabeled":  int(counts.get(-1, 0)),
        "total":      len(sessions),
    }


if __name__ == "__main__":
    from data_ingestion import generate_events
    from feature_engineering import engineer_features
    from behavioral_modeling import add_behavioral_scores
    from anomaly_detection import train_isolation_forest, score_sessions

    events   = generate_events()
    sessions = engineer_features(events)
    sessions = add_behavioral_scores(sessions)
    iso, scaler = train_isolation_forest(sessions)
    sessions = score_sessions(sessions, iso, scaler)
    sessions = generate_pseudo_labels(sessions)

    print(get_label_distribution(sessions))
    labeled, unlabeled = get_labeled_training_set(sessions)
    print(f"Labeled: {len(labeled)} | Unlabeled: {len(unlabeled)}")
