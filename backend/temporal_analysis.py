"""
Temporal Analysis Layer
------------------------
Computes sliding-window aggregations of risk signals per user.
Detects gradual behavior drift using historical rolling comparisons.
All comparisons are relative to each user's own history — no fixed time rules.
"""

import numpy as np
import pandas as pd
from typing import List


TEMPORAL_FEATURES = [
    "raw_anomaly_score",
    "user_deviation_score_norm",
    "peer_deviation_score_norm",
    "off_hours_probability",
    "sensitive_access_ratio",
    "privilege_usage_rate",
    "download_volume_mb",
]

SHORT_WINDOW = 5   # short-term window (recent activity)
LONG_WINDOW  = 20  # long-term window (stable baseline)


def add_temporal_features(sessions: pd.DataFrame) -> pd.DataFrame:
    """
    For each session, compute:
    - short-window rolling mean of each TEMPORAL_FEATURE  (recent trend)
    - long-window rolling mean                            (stable baseline)
    - temporal_deviation_score: how much short-window differs from long-window
      (normalised by long-window std — all relative to user history)

    No fixed thresholds: deviation is measured by how many long-window
    standard deviations the short-term average exceeds the long-term mean.
    """
    sessions = sessions.copy().sort_values(["user_id", "session_start"])

    # Safe feature list — only use columns that exist
    safe_features = [f for f in TEMPORAL_FEATURES if f in sessions.columns]

    all_results = []

    for uid, grp in sessions.groupby("user_id"):
        grp = grp.copy()

        for col in safe_features:
            vals = grp[col].fillna(0)
            grp[f"short_{col}"] = vals.shift(1).rolling(SHORT_WINDOW, min_periods=1).mean()
            grp[f"long_{col}"]  = vals.shift(1).rolling(LONG_WINDOW,  min_periods=3).mean()
            grp[f"long_std_{col}"] = vals.shift(1).rolling(LONG_WINDOW, min_periods=3).std().replace(0, 1.0).fillna(1.0)

        # Temporal deviation: mean of per-feature z-scores (short vs long)
        z_cols = []
        for col in safe_features:
            if f"short_{col}" in grp.columns and f"long_{col}" in grp.columns:
                z = (grp[f"short_{col}"] - grp[f"long_{col}"]) / (grp[f"long_std_{col}"] + 1e-8)
                z_cols.append(z.clip(-5, 5))  # winsorise outliers

        if z_cols:
            grp["temporal_deviation_score"] = pd.concat(z_cols, axis=1).mean(axis=1).fillna(0)
        else:
            grp["temporal_deviation_score"] = 0.0

        # Drift flag: top-5% temporal deviation within this user's own history
        tds = grp["temporal_deviation_score"]
        cutoff = tds.quantile(0.95) if len(tds) > 5 else tds.max()
        grp["temporal_drift_flag"] = (tds >= cutoff).astype(int)

        all_results.append(grp)

    result = pd.concat(all_results).sort_values("session_start").reset_index(drop=True)
    return result


def get_temporal_trend(
    sessions: pd.DataFrame,
    user_id: str,
    feature: str = "raw_anomaly_score",
    window: int = 10,
) -> pd.DataFrame:
    """
    Return a time-series DataFrame for a given user showing:
    - raw feature value
    - rolling mean (window)
    - rolling std (window)
    Useful for the frontend Trust Evolution and Risk Timeline charts.
    """
    user_sessions = (
        sessions[sessions["user_id"] == user_id]
        .sort_values("session_start")
        .copy()
    )

    if feature not in user_sessions.columns:
        return pd.DataFrame()

    vals = user_sessions[feature].fillna(0)
    user_sessions[f"{feature}_roll_mean"] = vals.rolling(window, min_periods=1).mean()
    user_sessions[f"{feature}_roll_std"]  = vals.rolling(window, min_periods=1).std().fillna(0)

    return user_sessions[["session_id", "session_start", feature,
                           f"{feature}_roll_mean", f"{feature}_roll_std"]]


def detect_behavior_drift(sessions: pd.DataFrame) -> pd.DataFrame:
    """
    Returns a summary per user showing whether significant drift was detected.
    Drift = sustained high temporal_deviation_score (above 75th percentile
    for the last N sessions — purely relative).
    """
    summary = []
    for uid, grp in sessions.groupby("user_id"):
        grp = grp.sort_values("session_start")
        recent = grp.tail(10)
        if "temporal_deviation_score" not in recent.columns:
            continue
        tds = recent["temporal_deviation_score"]
        p75 = tds.quantile(0.75)
        drift_fraction = (tds >= p75).mean()
        summary.append({
            "user_id":       uid,
            "role":          grp["role"].iloc[0],
            "drift_detected": drift_fraction > 0.4,
            "drift_score":    round(float(tds.mean()), 4),
        })
    return pd.DataFrame(summary)


if __name__ == "__main__":
    from data_ingestion import generate_events
    from feature_engineering import engineer_features
    from behavioral_modeling import add_behavioral_scores
    from anomaly_detection import train_isolation_forest, score_sessions

    events   = generate_events()
    sessions = engineer_features(events)
    sessions = add_behavioral_scores(sessions)
    iso, sc  = train_isolation_forest(sessions)
    sessions = score_sessions(sessions, iso, sc)
    sessions = add_temporal_features(sessions)
    print(sessions[["user_id", "temporal_deviation_score", "temporal_drift_flag"]].describe())
