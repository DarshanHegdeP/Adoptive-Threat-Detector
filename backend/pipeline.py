"""
Pipeline Orchestrator
----------------------
Runs the full ML pipeline end-to-end:
  ingest → engineer → behavioral model → anomaly detect → temporal →
  weak supervise → risk predict → trust evolve → policy → evaluate
"""

import pandas as pd
import numpy as np
from typing import Dict, Any

from data_ingestion import generate_events, get_user_catalog
from feature_engineering import engineer_features
from behavioral_modeling import add_behavioral_scores, get_peer_summary
from anomaly_detection import train_isolation_forest, score_sessions
from weak_supervision import generate_pseudo_labels, get_labeled_training_set, get_label_distribution
from risk_prediction import train_risk_model, predict_risk, get_feature_importances
from temporal_analysis import add_temporal_features, detect_behavior_drift
from trust_engine import evolve_trust_scores, get_user_trust_summary
from policy_engine import apply_policy, get_policy_summary
from evaluation import run_full_evaluation

# Cached pipeline results (in-memory, reset on each run)
_CACHE: Dict[str, Any] = {}


def run_pipeline(
    n_sessions_per_user: int = 60,
    anomaly_fraction: float = 0.05,
    force_retrain: bool = True,
) -> Dict[str, Any]:
    """
    Execute the complete ML pipeline and return all results.

    Parameters
    ----------
    n_sessions_per_user : int
        Number of sessions to generate per user.
    anomaly_fraction : float
        Fraction of anomalous sessions to inject.
    force_retrain : bool
        If True, retrain all models from scratch.

    Returns
    -------
    dict with keys:
        sessions, user_trust_summary, peer_summary, policy_summary,
        label_distribution, evaluation, feature_importances, drift_summary
    """
    global _CACHE

    # ── 1. Data Ingestion ─────────────────────────────────────────────────────
    events = generate_events(
        n_sessions_per_user=n_sessions_per_user,
        anomaly_fraction=anomaly_fraction,
    )

    # ── 2. Feature Engineering ────────────────────────────────────────────────
    sessions = engineer_features(events)

    # ── 3. Behavioral Modeling ────────────────────────────────────────────────
    sessions = add_behavioral_scores(sessions)
    peer_summary = get_peer_summary(sessions)

    # ── 4. Anomaly Detection ──────────────────────────────────────────────────
    iso, iso_scaler = train_isolation_forest(sessions)
    sessions = score_sessions(sessions, iso, iso_scaler)

    # ── 5. Temporal Analysis ──────────────────────────────────────────────────
    sessions = add_temporal_features(sessions)
    drift_summary = detect_behavior_drift(sessions)

    # ── 6. Weak Supervision ───────────────────────────────────────────────────
    sessions = generate_pseudo_labels(sessions)
    labeled, _ = get_labeled_training_set(sessions)
    label_dist = get_label_distribution(sessions)

    # ── 7. Risk Prediction ────────────────────────────────────────────────────
    try:
        clf, risk_scaler = train_risk_model(labeled)
        sessions = predict_risk(sessions, clf, risk_scaler)
        feat_importance = get_feature_importances(clf)
    except Exception as e:
        print(f"[WARNING] Risk model training failed: {e}. Using anomaly score proxy.")
        sessions["risk_probability"]      = sessions["relative_anomaly_percentile"] / 100.0
        sessions["prediction_confidence"] = 0.6
        feat_importance = {}

    # ── 8. Trust Evolution ────────────────────────────────────────────────────
    sessions = evolve_trust_scores(sessions)
    user_trust_summary = get_user_trust_summary(sessions)

    # ── 9. Policy Engine ──────────────────────────────────────────────────────
    sessions = apply_policy(sessions)
    policy_summary = get_policy_summary(sessions)

    # ── 10. Evaluation ────────────────────────────────────────────────────────
    evaluation = run_full_evaluation(sessions)

    _CACHE = {
        "sessions":          sessions,
        "user_trust_summary": user_trust_summary,
        "peer_summary":      peer_summary,
        "policy_summary":    policy_summary,
        "label_distribution": label_dist,
        "evaluation":        evaluation,
        "feature_importances": feat_importance,
        "drift_summary":     drift_summary,
        "user_catalog":      get_user_catalog(),
    }

    return _CACHE


def get_cache() -> Dict[str, Any]:
    """Return cached pipeline results (run pipeline first)."""
    if not _CACHE:
        return run_pipeline()
    return _CACHE


if __name__ == "__main__":
    results = run_pipeline()
    sessions = results["sessions"]
    print(f"\n✓ Pipeline complete")
    print(f"  Sessions : {len(sessions):,}")
    print(f"  Users    : {sessions['user_id'].nunique()}")
    print(f"  Policy   : {results['policy_summary']}")
    print(f"  Labels   : {results['label_distribution']}")
    print(f"  ROC-AUC  : {results['evaluation']['risk_model'].get('roc_auc')}")
    print(results["user_trust_summary"][["user_id","role","current_trust","trust_trend","action" if "action" in results["user_trust_summary"].columns else "mean_trust"]].head(10).to_string())
