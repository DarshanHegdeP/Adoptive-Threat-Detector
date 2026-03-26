"""
FastAPI Backend — Main Application
------------------------------------
All API routes for the Adaptive Insider Threat Detection System.
Runs the ML pipeline on startup and caches results in memory.
CORS enabled for the React frontend at localhost:5173.
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import pandas as pd
import numpy as np

from pipeline import run_pipeline, get_cache

app = FastAPI(
    title="Adaptive Insider Threat Detection API",
    description="UEBA system — fully data-driven, no hardcoded thresholds.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
        "http://localhost:5175",
        "http://127.0.0.1:5175",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Analyst Feedback Store (in-memory, extend with DB in production) ───────────
_FEEDBACK: List[dict] = []


def _safe_json(df: pd.DataFrame) -> list:
    """Convert DataFrame to JSON-safe list of dicts, handling NaN/Inf."""
    return (
        df
        .replace([np.inf, -np.inf], np.nan)
        .where(df.notna(), None)
        .to_dict(orient="records")
    )


# ── Startup: run the pipeline ──────────────────────────────────────────────────
@app.on_event("startup")
async def startup_event():
    print("[startup] Running ML pipeline...")
    run_pipeline()
    print("[startup] Pipeline complete. API ready.")


# ── Health Check ───────────────────────────────────────────────────────────────
@app.get("/api/health")
def health():
    return {"status": "ok"}


# ── Pipeline Re-run ────────────────────────────────────────────────────────────
@app.get("/api/pipeline/run")
def pipeline_run(
    n_sessions: int = 60,
    anomaly_fraction: float = 0.05,
):
    """Re-run the full ML pipeline and return summary stats."""
    results = run_pipeline(
        n_sessions_per_user=n_sessions,
        anomaly_fraction=anomaly_fraction,
        force_retrain=True,
    )
    return {
        "policy_summary":     results["policy_summary"],
        "label_distribution": results["label_distribution"],
        "evaluation": {
            k: v for k, v in results["evaluation"].get("risk_model", {}).items()
            if not isinstance(v, list)
        },
        "n_sessions": len(results["sessions"]),
        "n_users":    results["sessions"]["user_id"].nunique(),
    }


# ── Users List ─────────────────────────────────────────────────────────────────
@app.get("/api/users")
def get_users():
    """List all users with their current trust scores and latest action."""
    cache = get_cache()
    trust_df = cache["user_trust_summary"].copy()

    sessions = cache["sessions"]
    latest = sessions.sort_values("session_start").groupby("user_id").last().reset_index()
    latest = latest[["user_id", "action", "risk_probability", "prediction_confidence"]]

    merged = trust_df.merge(latest, on="user_id", how="left")
    return _safe_json(merged)


# ── Session Timeline ───────────────────────────────────────────────────────────
@app.get("/api/user/{user_id}/sessions")
def get_user_sessions(user_id: str, limit: int = 50):
    """Session timeline for a specific user."""
    cache = get_cache()
    sessions = cache["sessions"]
    user_sessions = sessions[sessions["user_id"] == user_id].sort_values("session_start")

    cols = [
        "session_id", "session_start", "login_hour", "session_duration_min",
        "files_accessed_count", "download_volume_mb", "command_frequency",
        "privilege_usage_rate", "sensitive_access_ratio", "off_hours_probability",
        "raw_anomaly_score", "relative_anomaly_percentile",
        "risk_probability", "prediction_confidence",
        "trust_score", "action", "policy_reason",
        "temporal_deviation_score", "temporal_drift_flag",
        "is_anomalous_ground_truth",
    ]
    available = [c for c in cols if c in user_sessions.columns]
    return _safe_json(user_sessions[available].tail(limit))


# ── Anomaly Scores ─────────────────────────────────────────────────────────────
@app.get("/api/user/{user_id}/anomaly")
def get_user_anomaly(user_id: str):
    """Anomaly scores over time for a specific user."""
    cache = get_cache()
    sessions = cache["sessions"]
    u = sessions[sessions["user_id"] == user_id].sort_values("session_start")
    cols = ["session_id", "session_start", "raw_anomaly_score",
            "relative_anomaly_percentile", "anomaly_label"]
    available = [c for c in cols if c in u.columns]
    return _safe_json(u[available])


# ── Anomaly Distribution (all users) ──────────────────────────────────────────
@app.get("/api/anomaly/distribution")
def get_anomaly_distribution():
    """Anomaly score distribution across all users for histogram visualization."""
    cache = get_cache()
    sessions = cache["sessions"]
    if "raw_anomaly_score" not in sessions.columns:
        return {}
    scores = sessions["raw_anomaly_score"].dropna().values
    hist, edges = np.histogram(scores, bins=30)
    return {
        "histogram":  hist.tolist(),
        "bin_edges":  [round(e, 4) for e in edges.tolist()],
        "mean":       round(float(np.mean(scores)), 4),
        "std":        round(float(np.std(scores)), 4),
        "p95":        round(float(np.percentile(scores, 95)), 4),
        "p99":        round(float(np.percentile(scores, 99)), 4),
    }


# ── Risk Probability ───────────────────────────────────────────────────────────
@app.get("/api/user/{user_id}/risk")
def get_user_risk(user_id: str):
    """Risk probability time-series for a specific user."""
    cache = get_cache()
    sessions = cache["sessions"]
    u = sessions[sessions["user_id"] == user_id].sort_values("session_start")
    cols = ["session_id", "session_start", "risk_probability", "prediction_confidence",
            "action", "policy_reason", "temporal_deviation_score"]
    available = [c for c in cols if c in u.columns]
    return _safe_json(u[available])


# ── Trust Score Evolution ──────────────────────────────────────────────────────
@app.get("/api/user/{user_id}/trust")
def get_user_trust(user_id: str):
    """Trust score evolution for a specific user."""
    cache = get_cache()
    sessions = cache["sessions"]
    u = sessions[sessions["user_id"] == user_id].sort_values("session_start")
    cols = ["session_id", "session_start", "trust_score", "trust_trend", "risk_probability"]
    available = [c for c in cols if c in u.columns]
    return _safe_json(u[available])


# ── Peer Comparison ────────────────────────────────────────────────────────────
@app.get("/api/user/{user_id}/peer")
def get_user_peer_comparison(user_id: str):
    """Compare a user's behavioral features against their peer group."""
    cache = get_cache()
    sessions = cache["sessions"]

    user_sessions = sessions[sessions["user_id"] == user_id]
    if user_sessions.empty:
        raise HTTPException(status_code=404, detail="User not found")

    role = user_sessions["role"].iloc[0]
    peer_sessions = sessions[(sessions["role"] == role) & (sessions["user_id"] != user_id)]

    from feature_engineering import BEHAVIORAL_FEATURES
    features = [f for f in BEHAVIORAL_FEATURES if f in sessions.columns]

    user_mean = user_sessions[features].mean()
    peer_mean  = peer_sessions[features].mean() if not peer_sessions.empty else user_sessions[features].mean()
    peer_std   = peer_sessions[features].std().fillna(1.0)  if not peer_sessions.empty else pd.Series([1.0]*len(features), index=features)

    rows = []
    for f in features:
        rows.append({
            "feature":    f,
            "user_value": round(float(user_mean.get(f, 0)), 4),
            "peer_mean":  round(float(peer_mean.get(f, 0)), 4),
            "peer_std":   round(float(peer_std.get(f, 1)), 4),
        })

    return {
        "user_id":     user_id,
        "role":        role,
        "comparisons": rows,
        "peer_count":  int(peer_sessions["user_id"].nunique()),
    }


# ── Alerts ────────────────────────────────────────────────────────────────────
@app.get("/api/alerts")
def get_alerts(limit: int = 50):
    """Top alerts sorted by risk_probability descending."""
    cache = get_cache()
    sessions = cache["sessions"]

    if "risk_probability" not in sessions.columns:
        return []

    alert_sessions = sessions[sessions["action"].isin(["warn", "restrict"])].copy()
    alert_sessions = alert_sessions.sort_values("risk_probability", ascending=False)

    cols = [
        "session_id", "user_id", "role", "session_start",
        "risk_probability", "prediction_confidence",
        "trust_score", "action", "policy_reason",
        "raw_anomaly_score", "temporal_drift_flag",
    ]
    available = [c for c in cols if c in alert_sessions.columns]
    return _safe_json(alert_sessions[available].head(limit))


# ── Evaluation Metrics ────────────────────────────────────────────────────────
@app.get("/api/evaluation")
def get_evaluation():
    """Model evaluation metrics."""
    cache = get_cache()
    eval_data = cache.get("evaluation", {})
    # Remove large list fields to keep response small
    risk = {k: v for k, v in eval_data.get("risk_model", {}).items()
             if not isinstance(v, list)}
    anomaly = eval_data.get("anomaly_detection", {})
    dists   = eval_data.get("distributions", {})

    return {
        "risk_model":           risk,
        "anomaly_detection":    anomaly,
        "feature_importances":  cache.get("feature_importances", {}),
        "label_distribution":   cache.get("label_distribution", {}),
        "policy_summary":       cache.get("policy_summary", {}),
        "score_distributions":  {
            k: {kk: vv for kk, vv in v.items() if kk != "histogram"}
            for k, v in dists.items()
        },
    }


# ── ROC / PR Curve Data ────────────────────────────────────────────────────────
@app.get("/api/evaluation/curves")
def get_evaluation_curves():
    """Full ROC and PR curve data for visualization."""
    cache = get_cache()
    risk = cache.get("evaluation", {}).get("risk_model", {})
    return {
        "roc": {"fpr": risk.get("roc_fpr", []), "tpr": risk.get("roc_tpr", [])},
        "pr":  {"precision": risk.get("pr_precision", []), "recall": risk.get("pr_recall", [])},
    }


# ── Drift Summary ──────────────────────────────────────────────────────────────
@app.get("/api/drift")
def get_drift_summary():
    """Behavior drift summary per user."""
    cache = get_cache()
    drift = cache.get("drift_summary", pd.DataFrame())
    if isinstance(drift, pd.DataFrame):
        return _safe_json(drift)
    return []


# ── Analyst Feedback ───────────────────────────────────────────────────────────
class FeedbackModel(BaseModel):
    session_id: str
    user_id: str
    analyst_label: str          # "true_positive", "false_positive", "needs_review"
    notes: Optional[str] = ""


@app.post("/api/feedback")
def submit_feedback(feedback: FeedbackModel):
    """Submit analyst feedback for a session alert."""
    entry = feedback.dict()
    _FEEDBACK.append(entry)
    return {"status": "received", "total_feedback": len(_FEEDBACK)}


@app.get("/api/feedback")
def get_feedback():
    """List all submitted analyst feedback."""
    return _FEEDBACK
