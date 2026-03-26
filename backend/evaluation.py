"""
Evaluation Layer
-----------------
Evaluates ML models using weakly-labeled data.
Primary metrics: ROC-AUC, Precision, Recall, F1-score.
Accuracy is deliberately excluded as primary metric due to class imbalance.
Also analyses anomaly score distributions and false positive rates.
"""

import numpy as np
import pandas as pd
from sklearn.metrics import (
    roc_auc_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    precision_recall_curve,
    roc_curve,
)
from typing import Dict


def evaluate_risk_model(sessions: pd.DataFrame) -> Dict:
    """
    Evaluate the risk prediction model against pseudo-labels.
    Only uses sessions where pseudo_label != -1 (labeled set).
    Returns a dict of evaluation metrics.
    """
    labeled = sessions[sessions["pseudo_label"] != -1].copy()

    if len(labeled) == 0 or "risk_probability" not in labeled.columns:
        return {"error": "No labeled data or risk predictions available."}

    y_true = labeled["pseudo_label"].values
    y_prob = labeled["risk_probability"].values
    y_pred = (y_prob >= 0.5).astype(int)  # 0.5 is the default Platt boundary

    # ROC-AUC
    try:
        auc = float(roc_auc_score(y_true, y_prob))
    except Exception:
        auc = None

    # Precision / Recall / F1
    prec   = float(precision_score(y_true, y_pred, zero_division=0))
    recall = float(recall_score(y_true, y_pred, zero_division=0))
    f1     = float(f1_score(y_true, y_pred, zero_division=0))

    # Confusion Matrix
    cm = confusion_matrix(y_true, y_pred).tolist()

    # ROC curve for visualization
    fpr, tpr, roc_thresholds = roc_curve(y_true, y_prob)
    # Precision-Recall curve
    precisions, recalls, pr_thresholds = precision_recall_curve(y_true, y_prob)

    # False positive rate at the data-derived threshold
    fpr_overall = float(np.mean(y_pred[y_true == 0] == 1)) if (y_true == 0).sum() > 0 else 0.0

    return {
        "roc_auc":                  auc,
        "precision":                round(prec, 4),
        "recall":                   round(recall, 4),
        "f1_score":                 round(f1, 4),
        "false_positive_rate":      round(fpr_overall, 4),
        "confusion_matrix":         cm,
        "roc_fpr":                  fpr.tolist(),
        "roc_tpr":                  tpr.tolist(),
        "pr_precision":             precisions.tolist(),
        "pr_recall":                recalls.tolist(),
        "n_high_risk":              int((y_true == 1).sum()),
        "n_low_risk":               int((y_true == 0).sum()),
    }


def evaluate_anomaly_detection(sessions: pd.DataFrame) -> Dict:
    """
    Evaluate anomaly detection using ground truth labels (simulation only).
    Computes AUC from raw anomaly scores vs. ground truth.
    In production, ground truth would not be available — replaced by weak labels.
    """
    if "is_anomalous_ground_truth" not in sessions.columns:
        return {}

    y_true = sessions["is_anomalous_ground_truth"].astype(int).values
    y_prob = sessions["raw_anomaly_score"].values

    try:
        auc = float(roc_auc_score(y_true, y_prob))
    except Exception:
        auc = None

    # Percentile-based labels vs ground truth
    if "anomaly_label" in sessions.columns:
        y_pred = sessions["anomaly_label"].values
        prec   = float(precision_score(y_true, y_pred, zero_division=0))
        recall = float(recall_score(y_true, y_pred, zero_division=0))
        f1     = float(f1_score(y_true, y_pred, zero_division=0))
    else:
        prec = recall = f1 = None

    return {
        "anomaly_roc_auc": auc,
        "anomaly_precision": round(prec, 4) if prec else None,
        "anomaly_recall":   round(recall, 4) if recall else None,
        "anomaly_f1":       round(f1, 4) if f1 else None,
    }


def get_score_distributions(sessions: pd.DataFrame) -> Dict:
    """
    Returns histogram data for anomaly scores and risk probabilities.
    Used by the frontend Anomaly Distribution view.
    """
    result = {}

    if "raw_anomaly_score" in sessions.columns:
        scores = sessions["raw_anomaly_score"].dropna().values
        hist, edges = np.histogram(scores, bins=30)
        result["anomaly_score"] = {
            "histogram":  hist.tolist(),
            "bin_edges":  edges.tolist(),
            "mean":       float(np.mean(scores)),
            "p95":        float(np.percentile(scores, 95)),
        }

    if "risk_probability" in sessions.columns:
        probs = sessions["risk_probability"].dropna().values
        hist, edges = np.histogram(probs, bins=20, range=(0, 1))
        result["risk_probability"] = {
            "histogram": hist.tolist(),
            "bin_edges": edges.tolist(),
            "mean":      float(np.mean(probs)),
            "p90":       float(np.percentile(probs, 90)),
        }

    return result


def run_full_evaluation(sessions: pd.DataFrame) -> Dict:
    """Combine all evaluation metrics into one dict."""
    return {
        "risk_model":        evaluate_risk_model(sessions),
        "anomaly_detection": evaluate_anomaly_detection(sessions),
        "distributions":     get_score_distributions(sessions),
    }


if __name__ == "__main__":
    from pipeline import run_pipeline
    results = run_pipeline()
    sessions = results["sessions"]
    eval_metrics = run_full_evaluation(sessions)
    for k, v in eval_metrics.items():
        print(f"\n--- {k} ---")
        for kk, vv in v.items():
            if not isinstance(vv, list):
                print(f"  {kk}: {vv}")
