"""
Behavioral Modeling Layer
--------------------------
Maintains per-user behavioral profiles (mean, covariance of features).
Computes peer group baselines by role/department.
Returns Mahalanobis distances and peer deviation scores.
All comparisons are learned from data — no hardcoded thresholds.
"""

import numpy as np
import pandas as pd
from scipy.spatial.distance import mahalanobis
from typing import Dict, Tuple
from feature_engineering import BEHAVIORAL_FEATURES


PROFILE_FEATURES = BEHAVIORAL_FEATURES + ["off_hours_probability"]


def build_user_profiles(sessions: pd.DataFrame) -> Dict[str, dict]:
    """
    Build per-user behavioral profile: mean vector + covariance matrix.
    Only uses the first 80% of each user's sessions as "baseline" to avoid
    contaminating profile with anomalous recent behavior.
    """
    profiles: Dict[str, dict] = {}

    for uid, grp in sessions.groupby("user_id"):
        grp = grp.sort_values("session_start")
        cutoff = max(5, int(len(grp) * 0.8))
        baseline = grp.head(cutoff)

        X = baseline[PROFILE_FEATURES].dropna().values
        if len(X) < 3:
            continue

        mean_vec = X.mean(axis=0)
        try:
            cov = np.cov(X.T)
            # Regularize covariance to ensure invertibility
            cov += np.eye(cov.shape[0]) * 1e-6
            inv_cov = np.linalg.inv(cov)
        except np.linalg.LinAlgError:
            cov = np.eye(len(PROFILE_FEATURES)) * 1e-6
            inv_cov = np.eye(len(PROFILE_FEATURES))

        profiles[uid] = {
            "mean":    mean_vec,
            "cov":     cov,
            "inv_cov": inv_cov,
            "n":       len(X),
        }

    return profiles


def build_peer_profiles(sessions: pd.DataFrame) -> Dict[str, dict]:
    """
    Build peer group profiles keyed by role.
    Used to compare individual users against their peer group.
    """
    peer_profiles: Dict[str, dict] = {}

    for role, grp in sessions.groupby("role"):
        X = grp[PROFILE_FEATURES].dropna().values
        if len(X) < 5:
            continue

        mean_vec = X.mean(axis=0)
        try:
            cov = np.cov(X.T)
            cov += np.eye(cov.shape[0]) * 1e-6
            inv_cov = np.linalg.inv(cov)
        except np.linalg.LinAlgError:
            cov = np.eye(len(PROFILE_FEATURES)) * 1e-6
            inv_cov = np.eye(len(PROFILE_FEATURES))

        peer_profiles[role] = {
            "mean":    mean_vec,
            "inv_cov": inv_cov,
            "n":       len(X),
        }

    return peer_profiles


def compute_mahalanobis(
    x: np.ndarray, mean: np.ndarray, inv_cov: np.ndarray
) -> float:
    """Compute Mahalanobis distance safely."""
    diff = x - mean
    try:
        dist = float(np.sqrt(diff @ inv_cov @ diff))
    except Exception:
        dist = float(np.linalg.norm(diff))
    return max(0.0, dist)


def compute_user_deviations(
    sessions: pd.DataFrame,
    user_profiles: Dict[str, dict],
) -> pd.Series:
    """
    For each session, compute Mahalanobis distance from the user's own profile.
    Returns a Series of deviation scores.
    """
    deviations = []
    for _, row in sessions.iterrows():
        uid = row["user_id"]
        if uid not in user_profiles:
            deviations.append(np.nan)
            continue
        p = user_profiles[uid]
        x = row[PROFILE_FEATURES].values.astype(float)
        nan_mask = np.isnan(x)
        x[nan_mask] = p["mean"][nan_mask]
        dist = compute_mahalanobis(x, p["mean"], p["inv_cov"])
        deviations.append(dist)

    return pd.Series(deviations, index=sessions.index, name="user_deviation_score")


def compute_peer_deviations(
    sessions: pd.DataFrame,
    peer_profiles: Dict[str, dict],
) -> pd.Series:
    """
    For each session, compute Mahalanobis distance from the user's peer group profile.
    """
    deviations = []
    for _, row in sessions.iterrows():
        role = row["role"]
        if role not in peer_profiles:
            deviations.append(np.nan)
            continue
        p = peer_profiles[role]
        x = row[PROFILE_FEATURES].values.astype(float)
        nan_mask = np.isnan(x)
        x[nan_mask] = p["mean"][nan_mask]
        dist = compute_mahalanobis(x, p["mean"], p["inv_cov"])
        deviations.append(dist)

    return pd.Series(deviations, index=sessions.index, name="peer_deviation_score")


def get_peer_summary(sessions: pd.DataFrame) -> pd.DataFrame:
    """
    Returns a role-level summary DataFrame: mean and std of each feature per role.
    Used by the frontend Peer Comparison view.
    """
    return (
        sessions.groupby("role")[PROFILE_FEATURES]
        .agg(["mean", "std"])
        .round(4)
    )


def add_behavioral_scores(sessions: pd.DataFrame) -> pd.DataFrame:
    """
    Full behavioral modeling: adds user_deviation_score and peer_deviation_score
    columns to the sessions DataFrame.
    """
    user_profiles = build_user_profiles(sessions)
    peer_profiles  = build_peer_profiles(sessions)

    sessions = sessions.copy()
    sessions["user_deviation_score"] = compute_user_deviations(sessions, user_profiles)
    sessions["peer_deviation_score"]  = compute_peer_deviations(sessions, peer_profiles)

    # Normalize deviation scores to [0, 1] relative to their own distributions
    for col in ["user_deviation_score", "peer_deviation_score"]:
        vmax = sessions[col].quantile(0.99)
        vmin = sessions[col].quantile(0.01)
        sessions[f"{col}_norm"] = (
            (sessions[col] - vmin) / (vmax - vmin + 1e-8)
        ).clip(0, 1)

    return sessions


if __name__ == "__main__":
    from data_ingestion import generate_events
    from feature_engineering import engineer_features

    events   = generate_events()
    sessions = engineer_features(events)
    sessions = add_behavioral_scores(sessions)
    print(sessions[["user_id", "user_deviation_score", "peer_deviation_score"]].describe())
