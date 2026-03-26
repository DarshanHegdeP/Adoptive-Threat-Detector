"""
Anomaly Detection Layer
------------------------
Trains an Isolation Forest on baseline (assumed normal) sessions.
Determines anomaly threshold using percentile-based calibration — NOT a fixed number.
Continuously updates model with new benign data (adaptive learning).
Outputs: raw_anomaly_score and relative_anomaly_percentile.
"""

import os
import numpy as np
import pandas as pd
import joblib
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import RobustScaler
from typing import Tuple

MODEL_DIR  = os.path.join(os.path.dirname(__file__), "models")
MODEL_PATH = os.path.join(MODEL_DIR, "isolation_forest.pkl")
SCALER_PATH = os.path.join(MODEL_DIR, "anomaly_scaler.pkl")

ANOMALY_FEATURES = [
    "files_accessed_count",
    "sensitive_access_ratio",
    "download_volume_mb",
    "command_frequency",
    "privilege_usage_rate",
    "session_duration_min",
    "mean_sensitivity",
    "max_privilege_level",
    "off_hours_probability",
    "user_deviation_score_norm",
    "peer_deviation_score_norm",
]

# Top percentile whose scores we label "anomalous" during calibration
# This is NOT a hardcoded threshold value — it's a percentile rank.
ANOMALY_PERCENTILE_CUTOFF = 95   # top 5% most anomalous


def _ensure_model_dir():
    os.makedirs(MODEL_DIR, exist_ok=True)


def get_feature_matrix(sessions: pd.DataFrame) -> np.ndarray:
    """Extract and fill NaN values for the anomaly feature matrix."""
    X = sessions[ANOMALY_FEATURES].copy()
    X = X.fillna(X.median())
    return X.values.astype(float)


def train_isolation_forest(
    sessions: pd.DataFrame,
    contamination: float = 0.05,
    n_estimators: int = 200,
) -> Tuple[IsolationForest, RobustScaler]:
    """
    Train an Isolation Forest on baseline sessions.
    contamination parameter is set to match the expected fraction of outliers
    in the training data (derived from domain context, not hardcoded scores).

    Returns the trained model and the fitted scaler.
    """
    _ensure_model_dir()
    X = get_feature_matrix(sessions)

    scaler = RobustScaler()
    X_scaled = scaler.fit_transform(X)

    iso = IsolationForest(
        n_estimators=n_estimators,
        contamination=contamination,
        random_state=42,
        n_jobs=-1,
    )
    iso.fit(X_scaled)

    joblib.dump(iso,    MODEL_PATH)
    joblib.dump(scaler, SCALER_PATH)
    return iso, scaler


def load_isolation_forest() -> Tuple[IsolationForest, RobustScaler]:
    if not os.path.exists(MODEL_PATH):
        raise FileNotFoundError("Isolation Forest model not found. Run train first.")
    return joblib.load(MODEL_PATH), joblib.load(SCALER_PATH)


def score_sessions(
    sessions: pd.DataFrame,
    iso: IsolationForest,
    scaler: RobustScaler,
) -> pd.DataFrame:
    """
    Score sessions using the trained Isolation Forest.
    sklearn's decision_function returns: higher = more normal, lower = more anomalous.
    We negate to get: higher = more anomalous (raw_anomaly_score).

    Then compute relative_anomaly_percentile using the score distribution itself
    (no fixed threshold).
    """
    X = get_feature_matrix(sessions)
    X_scaled = scaler.transform(X)

    # Negate so higher score = more anomalous
    raw_scores = -iso.decision_function(X_scaled)

    # Percentile rank within this batch
    sorted_scores = np.sort(raw_scores)
    percentiles = np.array([
        np.searchsorted(sorted_scores, s) / len(sorted_scores) * 100
        for s in raw_scores
    ])

    sessions = sessions.copy()
    sessions["raw_anomaly_score"]         = raw_scores
    sessions["relative_anomaly_percentile"] = percentiles

    # Calibrated label: top X% most anomalous → label=1 (purely data-driven)
    cutoff_score = np.percentile(raw_scores, ANOMALY_PERCENTILE_CUTOFF)
    sessions["anomaly_label"] = (raw_scores >= cutoff_score).astype(int)

    return sessions


def update_model_with_benign(
    new_benign_sessions: pd.DataFrame,
    existing_sessions: pd.DataFrame,
    contamination: float = 0.05,
) -> Tuple[IsolationForest, RobustScaler]:
    """
    Adaptive update: retrain on existing baseline + new benign sessions.
    Only benign sessions (anomaly_label=0) are added to the baseline.
    """
    if "anomaly_label" in existing_sessions.columns:
        benign_base = existing_sessions[existing_sessions["anomaly_label"] == 0]
    else:
        benign_base = existing_sessions

    combined = pd.concat([benign_base, new_benign_sessions], ignore_index=True)
    return train_isolation_forest(combined, contamination=contamination)


def get_anomaly_distribution(sessions: pd.DataFrame) -> dict:
    """
    Returns the anomaly score distribution statistics for visualization.
    """
    scores = sessions["raw_anomaly_score"].dropna().values
    return {
        "mean":   float(np.mean(scores)),
        "std":    float(np.std(scores)),
        "p50":    float(np.percentile(scores, 50)),
        "p75":    float(np.percentile(scores, 75)),
        "p90":    float(np.percentile(scores, 90)),
        "p95":    float(np.percentile(scores, 95)),
        "p99":    float(np.percentile(scores, 99)),
        "histogram": np.histogram(scores, bins=30)[0].tolist(),
        "bin_edges": np.histogram(scores, bins=30)[1].tolist(),
    }


if __name__ == "__main__":
    from data_ingestion import generate_events
    from feature_engineering import engineer_features
    from behavioral_modeling import add_behavioral_scores

    events   = generate_events()
    sessions = engineer_features(events)
    sessions = add_behavioral_scores(sessions)

    iso, scaler = train_isolation_forest(sessions)
    sessions    = score_sessions(sessions, iso, scaler)
    print(sessions[["user_id", "raw_anomaly_score", "relative_anomaly_percentile", "anomaly_label"]].describe())
    print(f"Anomalous sessions: {sessions['anomaly_label'].sum()} / {len(sessions)}")
