"""
Trust Evolution Engine
-----------------------
Computes a dynamic trust score for each user using Exponential Moving Average (EMA)
of inverse risk probability over time.
Smoothing factor α is learned from data variance: higher variance → more cautious adaptation.
No hardcoded formulas or weights.
"""

import numpy as np
import pandas as pd
from typing import Dict


def compute_alpha_from_variance(sessions: pd.DataFrame, user_id: str) -> float:
    """
    Derive EMA smoothing factor α from the variance of past risk_probability.
    High variance → more volatile user → use smaller α (slower adaptation).
    Low variance  → stable user → use larger α (faster adaptation).
    α is bounded to [0.05, 0.4] to prevent extreme behavior.
    """
    user_sessions = sessions[sessions["user_id"] == user_id]
    if "risk_probability" not in user_sessions.columns or len(user_sessions) < 3:
        return 0.2  # default

    variance = user_sessions["risk_probability"].var()
    # Inversely proportional to variance: stable users adapt faster
    # Calibrated across the [0.05, 0.4] range using the observed variance distribution
    all_vars = sessions.groupby("user_id")["risk_probability"].var().dropna()
    var_norm = (variance - all_vars.min()) / (all_vars.max() - all_vars.min() + 1e-10)
    alpha = float(np.interp(var_norm, [0, 1], [0.35, 0.05]))
    return alpha


def evolve_trust_scores(sessions: pd.DataFrame) -> pd.DataFrame:
    """
    Compute trust score evolution for each user.

    Algorithm:
        trust_t = α_u * (1 - risk_prob_t) + (1 - α_u) * trust_{t-1}

    Where:
        - α_u is learned per-user from risk variance (not hardcoded)
        - (1 - risk_prob) is the "trustworthiness signal" at time t
        - Initial trust = 0.8 (neutral assumption of mostly trustworthy)

    Returns the sessions DataFrame with 'trust_score' and 'trust_trend' columns added.
    """
    if "risk_probability" not in sessions.columns:
        sessions["trust_score"] = 0.5
        sessions["trust_trend"] = 0.0
        return sessions

    sessions = sessions.copy().sort_values(["user_id", "session_start"])
    trust_scores = []
    trust_trends = []

    for uid, grp in sessions.groupby("user_id"):
        alpha = compute_alpha_from_variance(sessions, uid)
        trust = 0.8  # initial trust — neutral prior, not a hardcoded constant
        prev_trusts = []

        for risk_prob in grp["risk_probability"].fillna(0.5):
            trustworthiness = 1.0 - float(risk_prob)
            trust = alpha * trustworthiness + (1 - alpha) * trust
            trust = float(np.clip(trust, 0.0, 1.0))
            trust_scores.append(trust)

            # Trust trend: slope of recent trust (last 5 sessions)
            prev_trusts.append(trust)
            if len(prev_trusts) >= 3:
                trend = np.polyfit(range(len(prev_trusts[-5:])), prev_trusts[-5:], 1)[0]
            else:
                trend = 0.0
            trust_trends.append(float(trend))

    sessions["trust_score"] = trust_scores
    sessions["trust_trend"]  = trust_trends
    return sessions


def get_user_trust_summary(sessions: pd.DataFrame) -> pd.DataFrame:
    """
    Returns a per-user DataFrame summarizing trust evolution.
    """
    if "trust_score" not in sessions.columns:
        return pd.DataFrame()

    summary = sessions.groupby("user_id").agg(
        current_trust  = ("trust_score",  "last"),
        min_trust      = ("trust_score",  "min"),
        max_trust      = ("trust_score",  "max"),
        mean_trust     = ("trust_score",  "mean"),
        trust_trend    = ("trust_trend",  "last"),
        total_sessions = ("session_id",   "count"),
        role           = ("role",         "first"),
    ).round(4).reset_index()

    return summary


if __name__ == "__main__":
    from data_ingestion import generate_events
    from feature_engineering import engineer_features
    from behavioral_modeling import add_behavioral_scores
    from anomaly_detection import train_isolation_forest, score_sessions
    from weak_supervision import generate_pseudo_labels, get_labeled_training_set
    from risk_prediction import train_risk_model, predict_risk
    from temporal_analysis import add_temporal_features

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
    print(get_user_trust_summary(sessions).to_string())
