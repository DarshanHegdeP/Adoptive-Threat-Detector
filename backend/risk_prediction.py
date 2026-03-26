"""
Risk Prediction Layer
----------------------
Trains a GradientBoostingClassifier on weakly-labeled data.
Inputs: anomaly score, behavioral deviation, peer deviation, temporal deviation.
Outputs: risk_probability (0-1), prediction_confidence.
No rule-based risk scoring — all decisions emerge from the learned model.
"""

import os
import numpy as np
import pandas as pd
import joblib
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.preprocessing import RobustScaler
from sklearn.calibration import CalibratedClassifierCV
from sklearn.model_selection import StratifiedShuffleSplit
from typing import Tuple

MODEL_DIR    = os.path.join(os.path.dirname(__file__), "models")
RISK_PATH    = os.path.join(MODEL_DIR, "risk_model.pkl")
RISK_SC_PATH = os.path.join(MODEL_DIR, "risk_scaler.pkl")

RISK_FEATURES = [
    "raw_anomaly_score",
    "relative_anomaly_percentile",
    "user_deviation_score_norm",
    "peer_deviation_score_norm",
    "temporal_deviation_score",   # added by temporal_analysis
    "z_files_accessed_count",
    "z_download_volume_mb",
    "z_privilege_usage_rate",
    "z_sensitive_access_ratio",
    "z_off_hours_probability",
    "off_hours_probability",
    "mean_sensitivity",
    "max_privilege_level",
]


def _ensure_model_dir():
    os.makedirs(MODEL_DIR, exist_ok=True)


def _safe_features(sessions: pd.DataFrame) -> pd.DataFrame:
    """Fill any missing RISK_FEATURES columns with 0 before use."""
    df = sessions.copy()
    for col in RISK_FEATURES:
        if col not in df.columns:
            df[col] = 0.0
    return df[RISK_FEATURES].fillna(0.0)


def train_risk_model(
    labeled_sessions: pd.DataFrame,
) -> Tuple[CalibratedClassifierCV, RobustScaler]:
    """
    Train GradientBoosting risk model on pseudo-labeled sessions.
    Uses Platt scaling (sigmoid calibration) to produce reliable probabilities.

    Returns calibrated classifier + scaler.
    """
    _ensure_model_dir()

    X = _safe_features(labeled_sessions).values.astype(float)
    y = labeled_sessions["pseudo_label"].values.astype(int)

    # Require at least both classes
    if len(np.unique(y)) < 2:
        raise ValueError("Need both high_risk and low_risk pseudo-labeled sessions to train.")

    scaler = RobustScaler()
    X_scaled = scaler.fit_transform(X)

    base_clf = GradientBoostingClassifier(
        n_estimators=200,
        max_depth=4,
        learning_rate=0.05,
        subsample=0.8,
        random_state=42,
    )

    # Wrap with probability calibration (sigmoid)
    calibrated = CalibratedClassifierCV(base_clf, method="sigmoid", cv=3)
    calibrated.fit(X_scaled, y)

    joblib.dump(calibrated, RISK_PATH)
    joblib.dump(scaler,     RISK_SC_PATH)
    return calibrated, scaler


def load_risk_model() -> Tuple[CalibratedClassifierCV, RobustScaler]:
    if not os.path.exists(RISK_PATH):
        raise FileNotFoundError("Risk model not found. Run train first.")
    return joblib.load(RISK_PATH), joblib.load(RISK_SC_PATH)


def predict_risk(
    sessions: pd.DataFrame,
    clf: CalibratedClassifierCV,
    scaler: RobustScaler,
) -> pd.DataFrame:
    """
    Predicts risk_probability and prediction_confidence for each session.
    prediction_confidence = max(P(0), P(1)) — how certain the model is.
    """
    X = _safe_features(sessions).values.astype(float)
    X_scaled = scaler.transform(X)

    proba = clf.predict_proba(X_scaled)  # shape (n, 2)
    risk_prob   = proba[:, 1]
    confidence  = proba.max(axis=1)

    sessions = sessions.copy()
    sessions["risk_probability"]      = risk_prob
    sessions["prediction_confidence"] = confidence
    return sessions


def get_feature_importances(clf: CalibratedClassifierCV) -> dict:
    """Extract feature importances from the underlying GradientBoosting model."""
    try:
        # CalibratedClassifierCV.calibrated_classifiers_[0].estimator
        base = clf.calibrated_classifiers_[0].estimator
        importances = base.feature_importances_
        return dict(zip(RISK_FEATURES, importances.round(4).tolist()))
    except Exception:
        return {}


if __name__ == "__main__":
    from data_ingestion import generate_events
    from feature_engineering import engineer_features
    from behavioral_modeling import add_behavioral_scores
    from anomaly_detection import train_isolation_forest, score_sessions
    from weak_supervision import generate_pseudo_labels, get_labeled_training_set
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
    print(sessions[["user_id", "risk_probability", "prediction_confidence"]].describe())
    print("Feature importances:", get_feature_importances(clf))
