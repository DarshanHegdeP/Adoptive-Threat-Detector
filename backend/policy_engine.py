"""
Policy Engine
--------------
Determines action (allow / warn / restrict) for each session.
Decision boundaries are derived from the training data distribution
(percentile cut-offs from pseudo-labeled data) — not from hardcoded thresholds.
Supports adaptive policy tuning via configurable percentile parameters.
"""

import numpy as np
import pandas as pd
from typing import Tuple


# These are PERCENTILE ranks, not value thresholds.
# They are configurable and can be adjusted based on analyst feedback.
RESTRICT_RISK_PERCENTILE = 90   # top 10% by risk probability → restrict
WARN_RISK_PERCENTILE     = 70   # next 20% → warn
# Below WARN_RISK_PERCENTILE → allow

TRUST_LOW_PERCENTILE     = 20   # bottom 20% trust scores → more strict
CONFIDENCE_MIN_PERCENTILE = 30  # below this confidence percentile → treat as uncertain


def _derive_boundaries(
    sessions: pd.DataFrame,
    restrict_pct: float = RESTRICT_RISK_PERCENTILE,
    warn_pct: float = WARN_RISK_PERCENTILE,
) -> Tuple[float, float]:
    """
    Compute the actual risk_probability values at the restrict and warn
    percentile ranks from the observed distribution.
    Returns (restrict_threshold, warn_threshold) as floats.
    """
    probs = sessions["risk_probability"].dropna().values
    if len(probs) == 0:
        return 0.8, 0.5  # fallback (only used if no data)
    restrict_thresh = float(np.percentile(probs, restrict_pct))
    warn_thresh     = float(np.percentile(probs, warn_pct))
    return restrict_thresh, warn_thresh


def apply_policy(
    sessions: pd.DataFrame,
    restrict_pct: float = RESTRICT_RISK_PERCENTILE,
    warn_pct: float     = WARN_RISK_PERCENTILE,
) -> pd.DataFrame:
    """
    Apply adaptive policy to assign an action to each session.

    Action logic (boundaries are data-derived, not hardcoded):
        restrict → session is in top restrict_pct% by risk_probability
                   AND trust_score is in bottom TRUST_LOW_PERCENTILE%
        warn     → session in top warn_pct% but not restrict range,
                   OR confidence is low (uncertain prediction)
        allow    → otherwise

    Trust score modulates the decision: a high-risk prediction for a
    long-trusted user results in warn rather than restrict.
    """
    sessions = sessions.copy()

    if "risk_probability" not in sessions.columns:
        sessions["action"] = "allow"
        sessions["policy_reason"] = "no_risk_data"
        return sessions

    restrict_thresh, warn_thresh = _derive_boundaries(sessions, restrict_pct, warn_pct)

    trust_low_thresh = float(
        sessions["trust_score"].quantile(TRUST_LOW_PERCENTILE / 100)
        if "trust_score" in sessions.columns else 0.3
    )
    conf_min_thresh = float(
        sessions["prediction_confidence"].quantile(CONFIDENCE_MIN_PERCENTILE / 100)
        if "prediction_confidence" in sessions.columns else 0.5
    )

    actions = []
    reasons = []

    for _, row in sessions.iterrows():
        risk  = row.get("risk_probability",      0.0)
        trust = row.get("trust_score",           0.8)
        conf  = row.get("prediction_confidence", 0.5)

        if risk >= restrict_thresh and trust <= trust_low_thresh:
            action = "restrict"
            reason = "high_risk_low_trust"
        elif risk >= restrict_thresh and trust > trust_low_thresh:
            # High risk but established trust → escalate to warn, not restrict
            action = "warn"
            reason = "high_risk_moderate_trust"
        elif risk >= warn_thresh or conf < conf_min_thresh:
            action = "warn"
            reason = "elevated_risk_or_low_confidence"
        else:
            action = "allow"
            reason = "normal_behavior"

        actions.append(action)
        reasons.append(reason)

    sessions["action"]        = actions
    sessions["policy_reason"] = reasons

    # Store the data-derived thresholds for transparency
    sessions["policy_restrict_threshold"] = restrict_thresh
    sessions["policy_warn_threshold"]     = warn_thresh

    return sessions


def get_policy_summary(sessions: pd.DataFrame) -> dict:
    """Returns action distribution stats."""
    if "action" not in sessions.columns:
        return {}
    counts = sessions["action"].value_counts().to_dict()
    return {
        "allow":    int(counts.get("allow",    0)),
        "warn":     int(counts.get("warn",     0)),
        "restrict": int(counts.get("restrict", 0)),
        "total":    len(sessions),
    }


if __name__ == "__main__":
    from data_ingestion import generate_events
    from feature_engineering import engineer_features
    from behavioral_modeling import add_behavioral_scores
    from anomaly_detection import train_isolation_forest, score_sessions
    from weak_supervision import generate_pseudo_labels, get_labeled_training_set
    from risk_prediction import train_risk_model, predict_risk
    from temporal_analysis import add_temporal_features
    from trust_engine import evolve_trust_scores

    events   = generate_events()
    sessions = engineer_features(events)
    sessions = add_behavioral_scores(sessions)
    iso, sc  = train_isolation_forest(sessions)
    sessions = score_sessions(sessions, iso, sc)
    sessions = add_temporal_features(sessions)
    sessions = generate_pseudo_labels(sessions)
    labeled, _ = get_labeled_training_set(sessions)
    clf, rsc = train_risk_model(labeled)
    sessions = predict_risk(sessions, clf, rsc)
    sessions = evolve_trust_scores(sessions)
    sessions = apply_policy(sessions)
    print(get_policy_summary(sessions))
    print(sessions[["user_id", "risk_probability", "trust_score", "action"]].head(20))
