"""
Feature Engineering Layer
--------------------------
Aggregates raw events into per-session feature vectors.
Computes rolling statistics (mean, std) per user.
Generates z-score normalized behavioral features.
Off-hours probability is learned from each user's login-hour distribution (KDE).
No hardcoded thresholds or rule-based flags anywhere.
"""

import numpy as np
import pandas as pd
from scipy.stats import gaussian_kde
from typing import Dict, Tuple


SENSITIVITY_MAP = {"low": 0, "medium": 1, "high": 2, "critical": 3}
COMMAND_MAP     = {"none": 0, "read": 1, "write": 2, "network": 3, "execute": 4, "system": 5}


def aggregate_sessions(events: pd.DataFrame) -> pd.DataFrame:
    """
    Aggregate raw event rows into one row per session with behavioral features.

    Returns
    -------
    pd.DataFrame  indexed by session_id with engineered features.
    """
    events = events.copy()
    events["sensitivity_num"] = events["resource_sensitivity"].map(SENSITIVITY_MAP).fillna(0)

    grp = events.groupby(["session_id", "user_id", "role", "department"])

    agg = grp.agg(
        files_accessed_count      = ("event_type",          lambda x: (x == "file_access").sum()),
        file_downloads_count      = ("event_type",          lambda x: (x == "file_download").sum()),
        command_count             = ("event_type",          lambda x: (x == "command_execution").sum()),
        privilege_action_count    = ("event_type",          lambda x: (x == "privilege_action").sum()),
        total_events              = ("event_type",          "count"),
        download_volume_mb        = ("data_volume_mb",      "sum"),
        max_privilege_level       = ("privilege_level",     "max"),
        mean_privilege_level      = ("privilege_level",     "mean"),
        mean_sensitivity          = ("sensitivity_num",     "mean"),
        max_sensitivity           = ("sensitivity_num",     "max"),
        sensitive_event_count     = ("sensitivity_num",     lambda x: (x >= 2).sum()),
        session_duration_min      = ("session_duration_min","first"),
        login_hour                = ("login_hour",          "first"),
        session_start             = ("timestamp",           "min"),
        is_anomalous_ground_truth = ("is_anomalous_ground_truth", "first"),
    ).reset_index()

    # Derived ratios — purely arithmetic, no thresholds
    agg["sensitive_access_ratio"] = (
        agg["sensitive_event_count"] / agg["total_events"].replace(0, np.nan)
    ).fillna(0)

    agg["privilege_usage_rate"] = (
        agg["privilege_action_count"] / agg["total_events"].replace(0, np.nan)
    ).fillna(0)

    agg["command_frequency"] = (
        agg["command_count"] / agg["session_duration_min"].replace(0, np.nan)
    ).fillna(0)

    agg["download_per_file"] = (
        agg["download_volume_mb"] / agg["files_accessed_count"].replace(0, np.nan)
    ).fillna(0)

    agg = agg.sort_values("session_start").reset_index(drop=True)
    return agg


def build_user_kde(sessions: pd.DataFrame) -> Dict[str, gaussian_kde]:
    """
    Fit a Gaussian KDE on each user's historical login hours.
    Used to compute off_hours_probability without any fixed boundary.
    """
    kde_map: Dict[str, gaussian_kde] = {}
    for uid, grp in sessions.groupby("user_id"):
        hours = grp["login_hour"].values
        if len(hours) >= 3:
            try:
                kde_map[uid] = gaussian_kde(hours, bw_method="silverman")
            except np.linalg.LinAlgError:
                pass
    return kde_map


def compute_off_hours_probability(sessions: pd.DataFrame, kde_map: Dict[str, gaussian_kde]) -> pd.Series:
    """
    Off-hours probability = 1 - normalized KDE density at the observed login hour.
    Higher value → less typical login time for that user → more "off-hours".
    All relative to each user's own distribution.
    """
    probs = []
    for _, row in sessions.iterrows():
        uid  = row["user_id"]
        hour = row["login_hour"]
        if uid in kde_map:
            kde  = kde_map[uid]
            # Evaluate density at current hour and at the distribution peak
            # to get a relative measure
            sample_points = np.linspace(0, 23, 200)
            densities     = kde(sample_points)
            peak_density  = densities.max()
            current_density = kde([hour])[0]
            rel_density = current_density / (peak_density + 1e-10)
            off_hours_prob = float(np.clip(1.0 - rel_density, 0, 1))
        else:
            off_hours_prob = 0.5  # unknown user — neutral
        probs.append(off_hours_prob)
    return pd.Series(probs, index=sessions.index, name="off_hours_probability")


def compute_rolling_user_stats(
    sessions: pd.DataFrame,
    feature_cols: list,
    window: int = 10,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    For each user and each feature, compute a rolling mean and std
    over the previous `window` sessions (not including the current one).
    Returns two DataFrames: rolling_mean, rolling_std — same index as sessions.
    """
    sessions = sessions.copy().sort_values(["user_id", "session_start"])

    roll_mean_rows = []
    roll_std_rows  = []

    for uid, grp in sessions.groupby("user_id"):
        means = grp[feature_cols].shift(1).rolling(window, min_periods=2).mean()
        stds  = grp[feature_cols].shift(1).rolling(window, min_periods=2).std().fillna(1.0)
        stds  = stds.replace(0, 1.0)  # avoid division by zero
        roll_mean_rows.append(means)
        roll_std_rows.append(stds)

    rolling_mean = pd.concat(roll_mean_rows).reindex(sessions.index).bfill().fillna(0)
    rolling_std  = pd.concat(roll_std_rows).reindex(sessions.index).bfill().fillna(1)

    return rolling_mean, rolling_std


def compute_zscore_features(
    sessions: pd.DataFrame,
    rolling_mean: pd.DataFrame,
    rolling_std: pd.DataFrame,
    feature_cols: list,
) -> pd.DataFrame:
    """
    Compute per-feature z-scores relative to each user's own rolling baseline.
    z = (x - rolling_mean) / rolling_std
    """
    zscores = (sessions[feature_cols].values - rolling_mean.values) / (rolling_std.values + 1e-8)
    return pd.DataFrame(zscores, columns=[f"z_{c}" for c in feature_cols], index=sessions.index)


BEHAVIORAL_FEATURES = [
    "files_accessed_count",
    "sensitive_access_ratio",
    "download_volume_mb",
    "command_frequency",
    "privilege_usage_rate",
    "session_duration_min",
    "mean_sensitivity",
    "max_privilege_level",
    "download_per_file",
]


def engineer_features(events: pd.DataFrame) -> pd.DataFrame:
    """
    Full feature engineering pipeline.

    1. Aggregate events to sessions.
    2. Fit per-user KDE and compute off_hours_probability.
    3. Compute rolling stats per user.
    4. Compute z-score deviations.

    Returns a single DataFrame with all original + derived features.
    """
    sessions = aggregate_sessions(events)

    # Off-hours probability
    kde_map = build_user_kde(sessions)
    sessions["off_hours_probability"] = compute_off_hours_probability(sessions, kde_map)

    all_features = BEHAVIORAL_FEATURES + ["off_hours_probability"]

    rolling_mean, rolling_std = compute_rolling_user_stats(sessions, all_features)
    zscores = compute_zscore_features(sessions, rolling_mean, rolling_std, all_features)

    # Add rolling stats and z-scores
    for col in all_features:
        sessions[f"roll_mean_{col}"] = rolling_mean[col].values
        sessions[f"roll_std_{col}"]  = rolling_std[col].values

    sessions = pd.concat([sessions, zscores], axis=1)
    sessions = sessions.sort_values("session_start").reset_index(drop=True)
    return sessions


if __name__ == "__main__":
    from data_ingestion import generate_events
    events = generate_events()
    sessions = engineer_features(events)
    print(f"Engineered {len(sessions)} sessions with {len(sessions.columns)} features.")
    print(sessions[["user_id", "session_id", "off_hours_probability", "z_files_accessed_count"]].head(10))
