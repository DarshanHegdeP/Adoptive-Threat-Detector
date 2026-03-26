# Adaptive Insider Threat Detection System — Full Project Documentation

> **Version:** 1.0.0 | **Last Updated:** March 2026  
> A fully data-driven UEBA (User and Entity Behavior Analytics) system. No hardcoded thresholds or rule-based logic — all decisions emerge from statistical modeling and machine learning.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Architecture Diagram](#2-architecture-diagram)
3. [Directory Structure](#3-directory-structure)
4. [How to Run the Project](#4-how-to-run-the-project)
5. [Backend — Module Reference](#5-backend--module-reference)
   - [data_ingestion.py](#51-data_ingestionpy)
   - [feature_engineering.py](#52-feature_engineeringpy)
   - [behavioral_modeling.py](#53-behavioral_modelingpy)
   - [anomaly_detection.py](#54-anomaly_detectionpy)
   - [temporal_analysis.py](#55-temporal_analysispy)
   - [weak_supervision.py](#56-weak_supervisionpy)
   - [risk_prediction.py](#57-risk_predictionpy)
   - [trust_engine.py](#58-trust_enginepy)
   - [policy_engine.py](#59-policy_enginepy)
   - [evaluation.py](#510-evaluationpy)
   - [pipeline.py](#511-pipelinepy)
   - [main.py (FastAPI)](#512-mainpy--fastapi-application)
6. [Algorithms Implemented](#6-algorithms-implemented)
7. [ML Pipeline Flow](#7-ml-pipeline-flow)
8. [REST API Reference](#8-rest-api-reference)
9. [Frontend Overview](#9-frontend-overview)
10. [Dependencies](#10-dependencies)
11. [Data Model](#11-data-model)

---

## 1. Project Overview

The **Adaptive Insider Threat Detection System** is a UEBA platform designed to detect anomalous or potentially malicious insider behavior by continuously learning from user activity.

### Key Design Principles

| Principle | Implementation |
|---|---|
| **No hardcoded thresholds** | All decision boundaries are derived from percentile ranks of the observed data distribution |
| **Adaptive learning** | Models update with new benign data; trust scores evolve over time |
| **Probabilistic risk** | Risk is expressed as a probability (0–1), not a binary flag |
| **Ethical telemetry** | Uses only application-level telemetry (no keystroke/camera monitoring) |
| **Transparency** | Every policy decision includes a human-readable `policy_reason` field |

### What It Does

- **Generates** synthetic user session events across 5 roles (analyst, developer, admin, hr, finance)
- **Engineers features** from raw events into normalized per-session behavioral vectors
- **Profiles behavior** per user and per peer group using Mahalanobis distance
- **Detects anomalies** unsupervisedly using Isolation Forest
- **Predicts risk probability** using a Gradient Boosting classifier trained on pseudo-labels
- **Tracks trust evolution** using an Exponential Moving Average per user over time
- **Enforces policy** (allow / warn / restrict) based on data-derived thresholds
- **Exposes results** via a FastAPI REST backend consumed by a React + Vite frontend

---

## 2. Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        REACT FRONTEND (Vite)                    │
│  RiskDashboard │ SessionTimeline │ AnomalyDistribution          │
│  TrustEvolution │ PeerComparison │ AlertsFeedback               │
└────────────────────────────┬────────────────────────────────────┘
                             │ HTTP REST via axios
                             │ /api/* proxied → localhost:8000
┌────────────────────────────▼────────────────────────────────────┐
│                    FastAPI Backend (main.py)                     │
│              CORS │ 14 API Routes │ Startup Pipeline Trigger     │
└────────────────────────────┬────────────────────────────────────┘
                             │ calls pipeline.py
┌────────────────────────────▼────────────────────────────────────┐
│                     Pipeline Orchestrator (pipeline.py)          │
│                                                                  │
│  data_ingestion → feature_engineering → behavioral_modeling      │
│       → anomaly_detection → temporal_analysis                    │
│       → weak_supervision → risk_prediction                       │
│       → trust_engine → policy_engine → evaluation               │
│                                                                  │
│  All results cached in-memory (_CACHE dict)                      │
└────────────────────────────┬────────────────────────────────────┘
                             │ joblib.dump / joblib.load
                    ┌────────▼────────────────┐
                    │    backend/models/       │
                    │  isolation_forest.pkl    │
                    │  anomaly_scaler.pkl      │
                    │  risk_model.pkl          │
                    │  risk_scaler.pkl         │
                    └──────────────────────────┘
```

---

## 3. Directory Structure

```
Threat Detector/
├── backend/                          # Python FastAPI backend
│   ├── main.py                       # FastAPI app & all API routes
│   ├── pipeline.py                   # End-to-end ML pipeline orchestrator
│   ├── data_ingestion.py             # Synthetic event generator & CSV loader
│   ├── feature_engineering.py        # Session aggregation & feature computation
│   ├── behavioral_modeling.py        # Per-user & peer-group behavioral profiles
│   ├── anomaly_detection.py          # Isolation Forest unsupervised detector
│   ├── temporal_analysis.py          # Drift detection & sliding window analysis
│   ├── weak_supervision.py           # Pseudo-label generator for supervised training
│   ├── risk_prediction.py            # Gradient Boosting risk classifier
│   ├── trust_engine.py               # EMA-based trust score evolution
│   ├── policy_engine.py              # Adaptive policy enforcement
│   ├── evaluation.py                 # Model evaluation metrics & curves
│   ├── requirements.txt              # Python dependencies
│   └── models/                       # Serialised ML model artifacts
│       ├── isolation_forest.pkl
│       ├── anomaly_scaler.pkl
│       ├── risk_model.pkl
│       └── risk_scaler.pkl
│
├── frontend/                         # React + Vite frontend
│   ├── src/
│   │   ├── App.jsx                   # Root app with BrowserRouter & route definitions
│   │   ├── main.jsx                  # React entry point
│   │   ├── index.css                 # Global styles
│   │   ├── api/
│   │   │   └── api.js                # Axios API client (all backend calls)
│   │   └── components/
│   │       ├── Sidebar.jsx           # Navigation sidebar
│   │       ├── RiskDashboard.jsx     # Main dashboard (/dashboard)
│   │       ├── SessionTimeline.jsx   # Per-user session timeline (/sessions)
│   │       ├── AnomalyDistribution.jsx  # Anomaly score chart (/anomaly)
│   │       ├── TrustEvolution.jsx    # Trust score evolution (/trust)
│   │       ├── PeerComparison.jsx    # User vs peer group (/peers)
│   │       └── AlertsFeedback.jsx    # Alerts & analyst feedback (/alerts)
│   ├── index.html                    # HTML entry point
│   ├── package.json                  # npm dependencies
│   └── vite.config.js                # Vite dev server + API proxy config
│
├── venv/                             # Python virtual environment
├── INSTRUCTIONS.md                   # Manual setup & run guide
├── setup_venv.ps1                    # One-time venv setup script
├── run_backend.ps1                   # PowerShell script to start backend
├── run_frontend.ps1                  # PowerShell script to start frontend
└── PROJECT_DOCUMENTATION.md         # This file
```

---

## 4. How to Run the Project

### Prerequisites

- Python 3.11+ installed
- Node.js 18+ and npm installed

### First-Time Setup

```powershell
# Create the Python virtual environment and install dependencies
.\setup_venv.ps1
```

### Running the Backend

```powershell
# Option A: Use the helper script
.\run_backend.ps1

# Option B: Manual
cd backend
..\venv\Scripts\Activate.ps1
uvicorn main:app --reload --port 8000
```

The backend starts at **http://127.0.0.1:8000**. On startup it automatically runs the full ML pipeline (~10–20 seconds). Swagger UI at http://127.0.0.1:8000/docs.

### Running the Frontend

```powershell
# Option A: Use the helper script
.\run_frontend.ps1

# Option B: Manual
cd frontend
npm run dev
```

The frontend starts at **http://localhost:5173**.

---

## 5. Backend — Module Reference

---

### 5.1 `data_ingestion.py`

**Purpose:** Generates synthetic user-entity behavioral event logs across 5 roles. Can also load real data from CSV.

**Constants & Configuration**

| Name | Value | Description |
|---|---|---|
| `ROLES` | `["analyst", "developer", "admin", "hr", "finance"]` | Supported user roles |
| `EVENT_TYPES` | 5 types | session_login, file_access, file_download, command_execution, privilege_action |
| `ROLE_PROFILES` | dict | Per-role Gaussian distribution parameters (mu, sigma) for files, downloads, privilege, commands |
| `USER_SCHEDULES` | dict | Per-user login-hour distribution (mean, std), populated by `_build_user_catalog` |

---

#### `_build_user_catalog(n_users: int = 30) → pd.DataFrame`

Creates a stable catalog of 30 synthetic users with randomly assigned roles and personal login-hour schedules.

- Assigns each user a unique ID (`U001`–`U030`)
- Samples login hour mean from `Uniform(7.5, 9.5)` and std from `Uniform(0.5, 1.5)` per user
- Stores each user's schedule in the global `USER_SCHEDULES` dict for later KDE fitting
- Returns a DataFrame with: `user_id`, `role`, `department`, `login_mean`, `login_std`

---

#### `generate_events(n_sessions_per_user=60, anomaly_fraction=0.05, start_date=datetime(2025,1,1)) → pd.DataFrame`

Main synthetic data generator. Returns one row per event.

**How it works:**
1. Iterates over every user in `USER_CATALOG`
2. For each session: decides if anomalous via `random() < anomaly_fraction`
   - **Normal session:** quantities drawn from role's baseline Gaussian distributions
   - **Anomalous session:** same distributions but with **4× higher file access**, **6× higher download**, **5× higher privilege rate**, and login hour shifted ±8 hours from normal
3. For each event within a session: randomly selects event type using weighted sampling proportional to activity level
4. Assigns resource sensitivity (`low/medium/high/critical`) — anomalous sessions skew towards `high/critical`
5. Returns time-sorted DataFrame

**Returns:** DataFrame with columns: `user_id`, `role`, `session_id`, `timestamp`, `event_type`, `data_volume_mb`, `privilege_level`, `login_hour`, `session_duration_min`, `is_anomalous_ground_truth`

---

#### `load_events_from_csv(path: str) → pd.DataFrame`

Loads a real event log from CSV. Validates that required columns exist (`user_id`, `role`, `session_id`, `timestamp`, `event_type`, `resource_sensitivity`, `data_volume_mb`, `privilege_level`). Raises `ValueError` if any are missing.

---

#### `get_user_catalog() → pd.DataFrame`

Returns a copy of the global `USER_CATALOG` DataFrame.

---

### 5.2 `feature_engineering.py`

**Purpose:** Transforms raw event-level rows into per-session feature vectors. Computes rolling user baselines and z-score deviations. Fits per-user KDE to learn off-hours patterns without any fixed time boundary.

**Key Constants**

| Name | Description |
|---|---|
| `SENSITIVITY_MAP` | `{"low":0, "medium":1, "high":2, "critical":3}` |
| `COMMAND_MAP` | `{"none":0, "read":1, "write":2, "network":3, "execute":4, "system":5}` |
| `BEHAVIORAL_FEATURES` | 9-element list of base features used throughout the system |

**`BEHAVIORAL_FEATURES`:**
```
files_accessed_count, sensitive_access_ratio, download_volume_mb,
command_frequency, privilege_usage_rate, session_duration_min,
mean_sensitivity, max_privilege_level, download_per_file
```

---

#### `aggregate_sessions(events: pd.DataFrame) → pd.DataFrame`

Aggregates raw event rows into one row per session.

**How it works:**
1. Maps sensitivity strings to numeric values
2. Groups by `(session_id, user_id, role, department)`
3. Computes: event type counts, total download volume, privilege level stats, session duration, login hour
4. Derives ratio features (no thresholds):
   - `sensitive_access_ratio` = sensitive events / total events
   - `privilege_usage_rate` = privilege actions / total events
   - `command_frequency` = command count / session duration
   - `download_per_file` = total download MB / files accessed

---

#### `build_user_kde(sessions: pd.DataFrame) → Dict[str, gaussian_kde]`

Fits a **Gaussian KDE** on each user's historical login hours using SciPy's `gaussian_kde` with Silverman's bandwidth rule. Requires at least 3 sessions. Returns `{user_id → gaussian_kde}`.

---

#### `compute_off_hours_probability(sessions, kde_map) → pd.Series`

Computes how "off-hours" each session login is, relative to the user's own learned schedule.

**How it works:**
1. Evaluates the user's KDE at 200 evenly-spaced points (0–23 hrs) to find the peak density
2. Evaluates the KDE at the actual login hour
3. `off_hours_probability = 1 − (current_density / peak_density)`, clipped to `[0, 1]`
4. Unknown users get neutral value `0.5`

No fixed hour cutoff — a "late" login for one user may be normal for another.

---

#### `compute_rolling_user_stats(sessions, feature_cols, window=10) → (rolling_mean, rolling_std)`

Computes rolling mean and std over the previous `window` sessions per user per feature.

**How it works:**
- Groups by `user_id`, sorts by `session_start`
- Uses `.shift(1)` before rolling to exclude the current session from its own baseline (no data leakage)
- `min_periods=2` to require at least 2 data points
- Zero std is replaced with 1.0 to avoid division errors
- Returns two DataFrames: `rolling_mean` and `rolling_std`

---

#### `compute_zscore_features(sessions, rolling_mean, rolling_std, feature_cols) → pd.DataFrame`

Computes per-feature z-scores relative to each user's own rolling baseline.

**Formula:** `z = (x − rolling_mean) / (rolling_std + 1e-8)`

Returns a DataFrame with columns `z_{feature}` — how many standard deviations the current session is from the user's own recent normal.

---

#### `engineer_features(events: pd.DataFrame) → pd.DataFrame`

The full feature engineering pipeline — calls all the above methods in order:
1. `aggregate_sessions`
2. `build_user_kde` + `compute_off_hours_probability`
3. `compute_rolling_user_stats` + `compute_zscore_features`
4. Adds `roll_mean_{feature}` and `roll_std_{feature}` columns for all features
5. Returns final enriched session-level DataFrame

---

### 5.3 `behavioral_modeling.py`

**Purpose:** Builds per-user and per-role behavioral profiles using mean vectors and covariance matrices. Computes Mahalanobis distance to measure how far a session deviates from the user's own baseline or their peer group.

**`PROFILE_FEATURES`:** `BEHAVIORAL_FEATURES` + `off_hours_probability` (10 features total)

---

#### `build_user_profiles(sessions: pd.DataFrame) → Dict[str, dict]`

Builds a mean vector + inverse covariance matrix profile for each user.

**How it works:**
1. Groups by `user_id`, sorts chronologically
2. Takes only the **first 80%** of sessions as the baseline — avoids contaminating the profile with recent suspicious behavior
3. Requires ≥ 3 baseline sessions
4. Computes `mean_vec` and `cov = np.cov(X.T)`, then regularizes with `cov += 1e-6 × I` (Tikhonov regularization for invertibility)
5. Falls back to identity matrix if `LinAlgError` occurs

Returns `{user_id: {mean, cov, inv_cov, n}}`

---

#### `build_peer_profiles(sessions: pd.DataFrame) → Dict[str, dict]`

Same logic as `build_user_profiles` but groups by `role`. Represents the typical behavior of each role's peer group. Requires ≥ 5 sessions per role.

Returns `{role: {mean, inv_cov, n}}`

---

#### `compute_mahalanobis(x, mean, inv_cov) → float`

Computes **Mahalanobis distance** between a feature vector and a profile.

**Formula:** `D = sqrt((x − mean)ᵀ × inv_cov × (x − mean))`

Falls back to Euclidean norm on failure. Returns `max(0.0, distance)`.

---

#### `compute_user_deviations(sessions, user_profiles) → pd.Series`

For each session, computes its Mahalanobis distance from the user's own profile. NaN feature values are imputed with the profile mean. Returns Series `user_deviation_score`.

---

#### `compute_peer_deviations(sessions, peer_profiles) → pd.Series`

Same as above but compares to the role-level peer group profile. Returns Series `peer_deviation_score`.

---

#### `get_peer_summary(sessions: pd.DataFrame) → pd.DataFrame`

Returns a role-level summary DataFrame showing mean and std of each `PROFILE_FEATURE` per role. Used by the `PeerComparison` frontend component.

---

#### `add_behavioral_scores(sessions: pd.DataFrame) → pd.DataFrame`

Main entry point. Orchestrates all behavioral modeling steps:
1. Builds user and peer profiles
2. Adds `user_deviation_score` and `peer_deviation_score` columns
3. **Normalizes** both scores to `[0, 1]` using the 1st–99th percentile range: `norm = (x − p01) / (p99 − p01 + 1e-8)`
4. Adds `user_deviation_score_norm` and `peer_deviation_score_norm`

---

### 5.4 `anomaly_detection.py`

**Purpose:** Trains and applies an **Isolation Forest** to assign unsupervised anomaly scores to each session. Anomaly threshold is data-derived (percentile-based), not a fixed value.

**Constants**

| Name | Value | Description |
|---|---|---|
| `ANOMALY_FEATURES` | 11 features | Feature set used by Isolation Forest |
| `ANOMALY_PERCENTILE_CUTOFF` | 95 | Top 5% by score → labeled anomalous |
| `MODEL_PATH` | `models/isolation_forest.pkl` | Saved model path |
| `SCALER_PATH` | `models/anomaly_scaler.pkl` | Saved scaler path |

**`ANOMALY_FEATURES`:**
```
files_accessed_count, sensitive_access_ratio, download_volume_mb,
command_frequency, privilege_usage_rate, session_duration_min,
mean_sensitivity, max_privilege_level, off_hours_probability,
user_deviation_score_norm, peer_deviation_score_norm
```

---

#### `get_feature_matrix(sessions: pd.DataFrame) → np.ndarray`

Extracts `ANOMALY_FEATURES` columns and fills NaN with column median. Returns a float numpy array.

---

#### `train_isolation_forest(sessions, contamination=0.05, n_estimators=200) → (IsolationForest, RobustScaler)`

Trains the Isolation Forest on the provided sessions.

**How it works:**
1. Extracts the feature matrix
2. Scales with **RobustScaler** (median/IQR scaling, robust to outliers)
3. Trains `IsolationForest(n_estimators=200, contamination=0.05, random_state=42, n_jobs=-1)`
4. Saves both model and scaler to `models/` via `joblib.dump`

`contamination=0.05` tells the model to expect ~5% outliers, matching `anomaly_fraction`.

---

#### `load_isolation_forest() → (IsolationForest, RobustScaler)`

Loads saved model and scaler from disk. Raises `FileNotFoundError` if not present.

---

#### `score_sessions(sessions, iso, scaler) → pd.DataFrame`

Scores all sessions.

**How it works:**
1. Transforms features with the fitted `RobustScaler`
2. Calls `iso.decision_function(X_scaled)` — sklearn returns higher = more normal
3. **Negates** the result so `raw_anomaly_score` is higher for more anomalous sessions
4. Computes `relative_anomaly_percentile` by rank-ordering within this batch
5. Sets `anomaly_label = 1` for sessions in the top `ANOMALY_PERCENTILE_CUTOFF`%

Adds: `raw_anomaly_score`, `relative_anomaly_percentile`, `anomaly_label`

---

#### `update_model_with_benign(new_benign_sessions, existing_sessions, contamination=0.05) → (IsolationForest, RobustScaler)`

Implements **adaptive retraining**. Filters `existing_sessions` to only keep `anomaly_label=0` rows, concatenates with `new_benign_sessions`, and retrains from scratch.

---

#### `get_anomaly_distribution(sessions: pd.DataFrame) → dict`

Returns statistical summary (mean, std, p50, p75, p90, p95, p99) and 30-bin histogram of `raw_anomaly_score`. Used by the `AnomalyDistribution` frontend component.

---

### 5.5 `temporal_analysis.py`

**Purpose:** Detects gradual **behavior drift** by comparing short-window (recent) rolling averages against long-window (stable baseline) rolling averages. All comparisons are relative to each user's own history — no fixed time rules.

**Constants**

| Name | Value | Description |
|---|---|---|
| `TEMPORAL_FEATURES` | 7 features | Features monitored for drift |
| `SHORT_WINDOW` | 5 sessions | Recent trend window |
| `LONG_WINDOW` | 20 sessions | Stable baseline window |

**`TEMPORAL_FEATURES`:**
```
raw_anomaly_score, user_deviation_score_norm, peer_deviation_score_norm,
off_hours_probability, sensitive_access_ratio, privilege_usage_rate, download_volume_mb
```

---

#### `add_temporal_features(sessions: pd.DataFrame) → pd.DataFrame`

Main method. Adds temporal drift signals to every session.

**How it works:**
1. Groups by `user_id`, sorts by `session_start`
2. For each temporal feature, computes short rolling mean, long rolling mean, and long rolling std (all using `.shift(1)` — no leakage)
3. Per-feature z-score: `z = (short_mean − long_mean) / (long_std + 1e-8)`, winsorized to `[-5, 5]`
4. `temporal_deviation_score` = mean of all per-feature z-scores
5. `temporal_drift_flag = 1` if `temporal_deviation_score` is in the **top 5% of that user's own history**

No fixed threshold — drift is defined as unusually high deviation for that specific user.

---

#### `get_temporal_trend(sessions, user_id, feature="raw_anomaly_score", window=10) → pd.DataFrame`

Returns a time-series DataFrame for one user and one feature showing raw value, rolling mean, and rolling std. Used by frontend charts.

---

#### `detect_behavior_drift(sessions: pd.DataFrame) → pd.DataFrame`

Produces a per-user drift summary.

**How it works:**
1. Examines the most recent 10 sessions per user
2. Computes the 75th percentile of their `temporal_deviation_score`
3. `drift_fraction` = fraction of recent sessions above that 75th percentile
4. `drift_detected = True` if `drift_fraction > 0.4`

Returns a DataFrame with: `user_id`, `role`, `drift_detected`, `drift_score`

---

### 5.6 `weak_supervision.py`

**Purpose:** Generates **pseudo-labels** for supervised learning without any manual annotation. Labels are assigned purely based on percentile ranks of the anomaly score — they adapt automatically to every dataset.

**Constants**

| Name | Value | Meaning |
|---|---|---|
| `HIGH_RISK_PERCENTILE` | 90 | Top 10% most anomalous → `high_risk` (label=1) |
| `LOW_RISK_PERCENTILE` | 40 | Bottom 40% most normal → `low_risk` (label=0) |

The middle 50% is ambiguous and excluded from training (label=−1).

---

#### `generate_pseudo_labels(sessions, high_risk_pct=90, low_risk_pct=40) → pd.DataFrame`

Assigns pseudo-labels to all sessions.

**How it works:**
1. Gets `raw_anomaly_score` for all sessions
2. `high_cutoff = np.percentile(scores, 90)`, `low_cutoff = np.percentile(scores, 40)`
3. Labels sessions: `1` if score ≥ high_cutoff, `0` if score ≤ low_cutoff, `-1` otherwise
4. Also adds `pseudo_label_quality` (confidence of the label)

---

#### `_compute_label_confidence(scores, high_cutoff, low_cutoff) → np.ndarray`

Internal helper. Confidence = how far a session's score is from the decision boundary, normalized to `[0, 1]`. Middle-band sessions get confidence = 0.

---

#### `get_labeled_training_set(sessions: pd.DataFrame) → (labeled_df, unlabeled_df)`

Splits sessions into labeled (`pseudo_label != -1`) and unlabeled (`pseudo_label == -1`) sets.

---

#### `get_label_distribution(sessions: pd.DataFrame) → dict`

Returns count of `high_risk`, `low_risk`, `unlabeled`, and `total` sessions.

---

### 5.7 `risk_prediction.py`

**Purpose:** Trains a **Gradient Boosting Classifier** with Platt scaling on pseudo-labeled data. Outputs `risk_probability` (0–1) and `prediction_confidence` for every session.

**`RISK_FEATURES` (13 total):**
```
raw_anomaly_score, relative_anomaly_percentile,
user_deviation_score_norm, peer_deviation_score_norm, temporal_deviation_score,
z_files_accessed_count, z_download_volume_mb, z_privilege_usage_rate,
z_sensitive_access_ratio, z_off_hours_probability,
off_hours_probability, mean_sensitivity, max_privilege_level
```

---

#### `_safe_features(sessions: pd.DataFrame) → pd.DataFrame`

Internal helper. Ensures all `RISK_FEATURES` columns exist (fills missing with 0.0). Returns only the `RISK_FEATURES` columns.

---

#### `train_risk_model(labeled_sessions: pd.DataFrame) → (CalibratedClassifierCV, RobustScaler)`

Trains the complete risk prediction model.

**How it works:**
1. Extracts the 13-feature matrix, scales with **RobustScaler**
2. Trains `GradientBoostingClassifier(n_estimators=200, max_depth=4, learning_rate=0.05, subsample=0.8, random_state=42)`
3. Wraps with **Platt scaling** (`CalibratedClassifierCV(method="sigmoid", cv=3)`) — maps raw classifier scores to reliable probabilities
4. Saves calibrated model and scaler to `models/`

---

#### `load_risk_model() → (CalibratedClassifierCV, RobustScaler)`

Loads the serialized risk model and scaler from disk.

---

#### `predict_risk(sessions, clf, scaler) → pd.DataFrame`

Predicts risk for all sessions.

- `risk_probability` = `clf.predict_proba(X)[:, 1]` — probability of being high-risk
- `prediction_confidence` = `max(P(low_risk), P(high_risk))` — certainty of the prediction

---

#### `get_feature_importances(clf: CalibratedClassifierCV) → dict`

Extracts feature importances from the underlying GradientBoosting base estimator (accessed via `clf.calibrated_classifiers_[0].estimator.feature_importances_`). Returns `{feature_name: importance_score}`.

---

### 5.8 `trust_engine.py`

**Purpose:** Computes a dynamic, per-user **trust score** that evolves session-by-session using Exponential Moving Average (EMA). The smoothing factor `α` is learned from each user's risk variance — not hardcoded.

---

#### `compute_alpha_from_variance(sessions, user_id) → float`

Derives the EMA smoothing factor `α` for a user.

**How it works:**
1. Computes variance of the user's `risk_probability` history
2. Normalizes the variance relative to all users (min-max)
3. Maps via interpolation: high variance → `α=0.05` (slow adaptation), low variance → `α=0.35` (fast adaptation)
4. Bounded to `[0.05, 0.4]`

**Intuition:** Volatile users adapt trust more slowly; stable users can adapt faster.

---

#### `evolve_trust_scores(sessions: pd.DataFrame) → pd.DataFrame`

Computes time-evolving trust scores for all users.

**EMA formula:**
```
trust_t = α_u × (1 − risk_prob_t) + (1 − α_u) × trust_{t−1}
```
- Initial trust = `0.8` (neutral prior)
- `(1 − risk_prob)` is the trustworthiness signal at each timestep
- `trust_trend` = slope of the last 5 trust values, computed via `np.polyfit(range, values, deg=1)`

Adds `trust_score` and `trust_trend` columns.

---

#### `get_user_trust_summary(sessions: pd.DataFrame) → pd.DataFrame`

Returns a per-user DataFrame with: `current_trust`, `min_trust`, `max_trust`, `mean_trust`, `trust_trend`, `total_sessions`, `role`.

---

### 5.9 `policy_engine.py`

**Purpose:** Converts risk and trust scores into actionable policy decisions: **allow**, **warn**, or **restrict**. All decision boundaries are derived from the data's own percentile distribution.

**Constants (all percentile-based, not value thresholds)**

| Name | Value | Meaning |
|---|---|---|
| `RESTRICT_RISK_PERCENTILE` | 90 | Top 10% by risk → candidate for restrict |
| `WARN_RISK_PERCENTILE` | 70 | Top 10–30% → candidate for warn |
| `TRUST_LOW_PERCENTILE` | 20 | Bottom 20% trust → stricter action applied |
| `CONFIDENCE_MIN_PERCENTILE` | 30 | Below 30th confidence percentile → treat as uncertain |

---

#### `_derive_boundaries(sessions, restrict_pct=90, warn_pct=70) → (restrict_thresh, warn_thresh)`

Computes the actual `risk_probability` values at the given percentile cutoffs from the observed distribution. Falls back to `(0.8, 0.5)` if no data is present.

---

#### `apply_policy(sessions, restrict_pct=90, warn_pct=70) → pd.DataFrame`

Main policy decision engine. Assigns action and reason to every session.

**Decision Logic:**

| Condition | Action | Reason |
|---|---|---|
| `risk ≥ restrict_thresh` AND `trust ≤ trust_low_thresh` | `restrict` | `high_risk_low_trust` |
| `risk ≥ restrict_thresh` AND `trust > trust_low_thresh` | `warn` | `high_risk_moderate_trust` |
| `risk ≥ warn_thresh` OR `confidence < conf_min_thresh` | `warn` | `elevated_risk_or_low_confidence` |
| Otherwise | `allow` | `normal_behavior` |

Trust modulates the decision: a high-risk prediction for a long-trusted user results in `warn` instead of `restrict`.

Adds: `action`, `policy_reason`, `policy_restrict_threshold`, `policy_warn_threshold`

---

#### `get_policy_summary(sessions: pd.DataFrame) → dict`

Returns counts: `{"allow": n, "warn": n, "restrict": n, "total": n}`

---

### 5.10 `evaluation.py`

**Purpose:** Evaluates ML model performance using multiple metrics. ROC-AUC is the primary metric (not accuracy) due to class imbalance.

---

#### `evaluate_risk_model(sessions: pd.DataFrame) → dict`

Evaluates the Gradient Boosting risk model against pseudo-labels (only labeled rows where `pseudo_label != -1`).

**Metrics computed:**
- **ROC-AUC** — primary metric, robust to class imbalance
- **Precision** — TP / (TP + FP)
- **Recall** — TP / (TP + FN)
- **F1-score** — harmonic mean of precision and recall
- **False Positive Rate** — fraction of benign sessions flagged as high-risk
- **Confusion matrix** (2×2)
- Full **ROC curve** (fpr, tpr arrays)
- Full **Precision-Recall curve** arrays

---

#### `evaluate_anomaly_detection(sessions: pd.DataFrame) → dict`

Evaluates the Isolation Forest against `is_anomalous_ground_truth` (available in simulation only). Returns: `anomaly_roc_auc`, `anomaly_precision`, `anomaly_recall`, `anomaly_f1`.

---

#### `get_score_distributions(sessions: pd.DataFrame) → dict`

Returns 30-bin histogram data for `raw_anomaly_score` and 20-bin histogram for `risk_probability`. Includes mean and key percentile stats for each. Used by the `AnomalyDistribution` frontend component.

---

#### `run_full_evaluation(sessions: pd.DataFrame) → dict`

Combines all evaluation results into one dict: `{"risk_model": ..., "anomaly_detection": ..., "distributions": ...}`

---

### 5.11 `pipeline.py`

**Purpose:** The central orchestrator. Executes all 10 pipeline stages in order and stores results in a module-level in-memory cache `_CACHE`.

---

#### `run_pipeline(n_sessions_per_user=60, anomaly_fraction=0.05, force_retrain=True) → dict`

Executes the complete ML pipeline.

**10 Sequential Stages:**

| Stage | Module called | What happens |
|---|---|---|
| 1. Data Ingestion | `data_ingestion.generate_events` | Generate 30 users × 60 sessions of synthetic events |
| 2. Feature Engineering | `feature_engineering.engineer_features` | Aggregate events → per-session feature vectors, KDE, rolling z-scores |
| 3. Behavioral Modeling | `behavioral_modeling.add_behavioral_scores` | Build user/peer profiles, compute Mahalanobis distances |
| 4. Anomaly Detection | `anomaly_detection.train_isolation_forest` + `score_sessions` | Train Isolation Forest, score all sessions |
| 5. Temporal Analysis | `temporal_analysis.add_temporal_features` + `detect_behavior_drift` | Compute temporal drift scores and per-user drift summary |
| 6. Weak Supervision | `weak_supervision.generate_pseudo_labels` | Assign pseudo-labels from anomaly score percentiles |
| 7. Risk Prediction | `risk_prediction.train_risk_model` + `predict_risk` | Train Gradient Boosting, predict risk probabilities |
| 8. Trust Evolution | `trust_engine.evolve_trust_scores` | Compute EMA-based trust scores per user |
| 9. Policy Engine | `policy_engine.apply_policy` | Assign allow/warn/restrict to every session |
| 10. Evaluation | `evaluation.run_full_evaluation` | Compute AUC, F1, confusion matrix, distributions |

**Error handling:** If risk model training fails (e.g., insufficient labeled sessions), falls back to `relative_anomaly_percentile / 100` as a risk proxy.

All results stored in `_CACHE` dict with keys: `sessions`, `user_trust_summary`, `peer_summary`, `policy_summary`, `label_distribution`, `evaluation`, `feature_importances`, `drift_summary`, `user_catalog`.

---

#### `get_cache() → dict`

Returns the cached pipeline results. Automatically runs the pipeline if cache is empty.

---

### 5.12 `main.py` — FastAPI Application

**Purpose:** The FastAPI web server. Exposes all ML pipeline results via 14 REST endpoints.

**CORS Origins configured:**
```
http://localhost:5173, http://127.0.0.1:5173
http://localhost:5174, http://127.0.0.1:5174
http://localhost:5175, http://127.0.0.1:5175
```

**In-memory stores:**
- `_FEEDBACK: List[dict]` — analyst feedback submitted via the API

---

#### `_safe_json(df: pd.DataFrame) → list`

Converts a DataFrame to a JSON-safe list of dicts. Replaces `inf`, `-inf`, and `NaN` with `None` to prevent JSON serialization errors.

---

#### `startup_event()` (async, `@app.on_event("startup")`)

FastAPI lifecycle event. Called once when the server starts. Automatically triggers `run_pipeline()` to train all models and populate the cache. API is ready to serve after this completes.

---

## 6. Algorithms Implemented

### 1. Gaussian Distribution Sampling
**Module:** `data_ingestion.py` | **Where:** `generate_events()`

Used to generate realistic per-session behavioral quantities. Each role has its own set of Gaussian parameters (mu, sigma) for files accessed, download volume, privilege rate, and command frequency. Anomalous sessions are generated from the same distributions but with scaled-up means (e.g., 4× file access, 6× downloads).

---

### 2. Gaussian Kernel Density Estimation (KDE) — Silverman Bandwidth
**Module:** `feature_engineering.py` | **Where:** `build_user_kde()`, `compute_off_hours_probability()`

Each user's historical login hours are used to fit a Gaussian KDE (via SciPy `gaussian_kde` with Silverman's rule-of-thumb bandwidth). The KDE is then evaluated at 200 evenly-spaced points to find the density peak. `off_hours_probability = 1 − (density at actual hour / peak density)` — so it is fully relative to each user's own normal schedule, with no fixed "off-hours" cutoff.

---

### 3. Rolling Window Statistics (Mean & Std)
**Module:** `feature_engineering.py`, `temporal_analysis.py` | **Where:** `compute_rolling_user_stats()`, `add_temporal_features()`

For each user and each feature, rolling mean and std are computed over a sliding window of previous sessions (`.shift(1)` ensures the current session is excluded from its own baseline). In `temporal_analysis.py`, two windows are used: `SHORT_WINDOW=5` for recent trend and `LONG_WINDOW=20` for stable baseline.

---

### 4. Z-Score Normalization (Per-User Rolling Baseline)
**Module:** `feature_engineering.py` | **Where:** `compute_zscore_features()`

Z-scores are computed relative to each user's own rolling baseline: `z = (x − rolling_mean) / (rolling_std + 1e-8)`. This captures how many standard deviations a session deviates from that specific user's recent normal, not a population-wide average. These z-scores are later used as input features to the risk model.

---

### 5. Mahalanobis Distance
**Module:** `behavioral_modeling.py` | **Where:** `compute_mahalanobis()`, `compute_user_deviations()`, `compute_peer_deviations()`

Measures how far a session's feature vector is from a user's (or role's) mean profile, accounting for feature correlations via the inverse covariance matrix: `D = sqrt((x−mean)ᵀ × Σ⁻¹ × (x−mean))`. Unlike Euclidean distance, Mahalanobis distance is scale-invariant and handles correlated features. Used to produce `user_deviation_score` and `peer_deviation_score`.

---

### 6. Tikhonov (Ridge) Regularization on Covariance Matrix
**Module:** `behavioral_modeling.py` | **Where:** `build_user_profiles()`, `build_peer_profiles()`

To ensure the covariance matrix is always invertible (required for Mahalanobis distance), a small value is added to the diagonal: `cov += 1e-6 × I`. This prevents singular matrices that arise when features are perfectly correlated or when there is insufficient data.

---

### 7. Isolation Forest (Unsupervised Anomaly Detection)
**Module:** `anomaly_detection.py` | **Where:** `train_isolation_forest()`, `score_sessions()`

An ensemble of 200 random decision trees that isolates anomalies by randomly splitting feature values. Anomalous sessions need fewer splits to isolate (they are "easier to separate"). sklearn's `decision_function` output is negated so that higher `raw_anomaly_score` = more anomalous. Trained with `contamination=0.05` to match the expected 5% anomaly rate.

---

### 8. RobustScaler (Median/IQR Feature Scaling)
**Module:** `anomaly_detection.py`, `risk_prediction.py` | **Where:** Before every model training and inference call

Scales features using `(x − median) / IQR` instead of mean/std. This is robust to outliers in behavioral data, which is important since anomalous sessions are intentional outliers that should not distort the scaling of normal sessions.

---

### 9. Percentile-Based Calibration (Data-Driven Thresholds)
**Module:** `anomaly_detection.py`, `weak_supervision.py`, `policy_engine.py` | **Where:** `score_sessions()`, `generate_pseudo_labels()`, `_derive_boundaries()`

Instead of hardcoding score thresholds, all decision boundaries are derived from `np.percentile()` on the actual observed score distribution. For example, `anomaly_label=1` is assigned to the top 5% of anomaly scores; the risk model's `restrict` action applies to the top 10% of risk probabilities. This ensures thresholds automatically adapt to any dataset.

---

### 10. Weak Supervision / Pseudo-Labeling
**Module:** `weak_supervision.py` | **Where:** `generate_pseudo_labels()`

Generates training labels without manual annotation. The top 10% most anomalous sessions by `raw_anomaly_score` are labeled `high_risk=1`; the bottom 40% are labeled `low_risk=0`; the middle 50% are excluded (`-1`) as ambiguous. Label confidence is also computed (how far each score is from the boundary). This allows a supervised risk classifier to be trained with zero manual labels.

---

### 11. Gradient Boosting Classification
**Module:** `risk_prediction.py` | **Where:** `train_risk_model()`, `predict_risk()`

A `GradientBoostingClassifier` with 200 trees, depth 4, learning rate 0.05, and 80% subsampling is trained on the pseudo-labeled sessions. It learns from 13 features combining anomaly scores, z-scores, Mahalanobis distances, and temporal deviation — producing a unified `risk_probability` for each session.

---

### 12. Platt Scaling (Sigmoid Probability Calibration)
**Module:** `risk_prediction.py` | **Where:** `train_risk_model()` via `CalibratedClassifierCV`

Raw Gradient Boosting output scores are not guaranteed to be well-calibrated probabilities. `CalibratedClassifierCV(method="sigmoid", cv=3)` wraps the base classifier and fits a sigmoid function (Platt scaling) to map raw scores to reliable probabilities. The result is that `risk_probability=0.8` genuinely means "80% likely high-risk."

---

### 13. Short/Long Window Drift Detection
**Module:** `temporal_analysis.py` | **Where:** `add_temporal_features()`, `detect_behavior_drift()`

For each temporal feature, a z-score is computed between the 5-session short-window mean and the 20-session long-window mean. The composite `temporal_deviation_score` is the mean of these per-feature z-scores, giving a single signal for how much a user's recent behavior has drifted from their own stable baseline. `temporal_drift_flag=1` when this score enters the user's own top 5%.

---

### 14. Exponential Moving Average (EMA) for Trust Score
**Module:** `trust_engine.py` | **Where:** `evolve_trust_scores()`

Trust evolves session-by-session with: `trust_t = α × (1 − risk_prob_t) + (1 − α) × trust_{t−1}`. The EMA smooths out noisy one-off risk spikes and rewards sustained trustworthy behavior. Initial trust = 0.8 (neutral prior). The smoothing factor `α` is derived per user from variance in their risk history.

---

### 15. Variance-Adaptive EMA Smoothing Factor (α)
**Module:** `trust_engine.py` | **Where:** `compute_alpha_from_variance()`

Instead of a fixed `α` for all users, each user's EMA smoothing factor is derived from the variance of their own risk probability history. High-variance (erratic) users get small `α` (slow trust adaptation); low-variance (stable) users get large `α` (fast adaptation). The mapping uses `np.interp` over `[0.05, 0.4]`, normalized by the global variance distribution.

---

### 16. Linear Trend Regression (Trust Trend)
**Module:** `trust_engine.py` | **Where:** `evolve_trust_scores()` via `np.polyfit`

The slope of the last 5 trust scores is computed using `np.polyfit(range(5), last_5_trusts, deg=1)`. A positive slope means trust is improving; a negative slope signals a declining trust trajectory. This is stored as `trust_trend` and exposed in the API for frontend visualization.

---

### 17. ROC-AUC & Precision-Recall Evaluation
**Module:** `evaluation.py` | **Where:** `evaluate_risk_model()`, `evaluate_anomaly_detection()`

ROC-AUC (area under the Receiver Operating Characteristic curve) is used as the primary model performance metric because it is robust to class imbalance. Full ROC and Precision-Recall curve arrays are also computed for visualization. Accuracy is deliberately excluded as a metric.

---

## 7. ML Pipeline Flow

```
Raw Events (data_ingestion.py)
    │  generate_events() → 30 users × 60 sessions
    ▼
Session Aggregation (feature_engineering.py)
    │  aggregate_sessions() → 1 row per session
    │  build_user_kde() → Gaussian KDE per user login hours
    │  compute_off_hours_probability() → off_hours_probability
    │  compute_rolling_user_stats() → rolling mean, std per user
    │  compute_zscore_features() → z_{feature} columns
    ▼
Behavioral Modeling (behavioral_modeling.py)
    │  build_user_profiles() → mean + inv_cov per user
    │  build_peer_profiles() → mean + inv_cov per role
    │  compute_user_deviations() → user_deviation_score
    │  compute_peer_deviations() → peer_deviation_score
    │  normalize → *_norm columns
    ▼
Anomaly Detection (anomaly_detection.py)
    │  RobustScaler → scaled features
    │  IsolationForest.fit() → serialized to models/
    │  score_sessions() → raw_anomaly_score, percentile, anomaly_label
    ▼
Temporal Analysis (temporal_analysis.py)
    │  add_temporal_features() → temporal_deviation_score, drift_flag
    │  detect_behavior_drift() → per-user drift summary
    ▼
Weak Supervision (weak_supervision.py)
    │  generate_pseudo_labels() → label 1 / 0 / -1
    │  get_labeled_training_set() → filter labeled rows
    ▼
Risk Prediction (risk_prediction.py)
    │  GradientBoostingClassifier + Platt scaling
    │  predict_risk() → risk_probability, prediction_confidence
    ▼
Trust Evolution (trust_engine.py)
    │  compute_alpha_from_variance() → per-user α
    │  EMA: trust_t = α×(1−risk) + (1−α)×trust_{t-1}
    │  np.polyfit → trust_trend (slope)
    ▼
Policy Engine (policy_engine.py)
    │  _derive_boundaries() → data-derived thresholds
    │  apply_policy() → allow / warn / restrict + policy_reason
    ▼
Evaluation (evaluation.py)
    │  ROC-AUC, F1, confusion matrix, score distributions
    ▼
_CACHE → served by FastAPI (main.py)
```

---

## 8. REST API Reference

All endpoints served at `http://localhost:8000`.

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Health check → `{"status": "ok"}` |
| `GET` | `/api/pipeline/run` | Re-run ML pipeline; returns summary stats |
| `GET` | `/api/users` | All users with trust scores and latest risk |
| `GET` | `/api/user/{user_id}/sessions` | Session timeline for a specific user |
| `GET` | `/api/user/{user_id}/anomaly` | Anomaly scores over time for a user |
| `GET` | `/api/user/{user_id}/risk` | Risk probability time-series for a user |
| `GET` | `/api/user/{user_id}/trust` | Trust score evolution for a user |
| `GET` | `/api/user/{user_id}/peer` | User vs role-group peer comparison |
| `GET` | `/api/alerts` | Top sessions by risk (action=warn/restrict) |
| `GET` | `/api/evaluation` | Model evaluation metrics |
| `GET` | `/api/evaluation/curves` | Full ROC and PR curve arrays |
| `GET` | `/api/anomaly/distribution` | Anomaly score histogram (30 bins) |
| `GET` | `/api/drift` | Per-user behavior drift summary |
| `POST` | `/api/feedback` | Submit analyst feedback for a session |
| `GET` | `/api/feedback` | List all submitted analyst feedback |

### Pipeline Re-run Parameters

`GET /api/pipeline/run?n_sessions=60&anomaly_fraction=0.05`

| Param | Default | Description |
|---|---|---|
| `n_sessions` | 60 | Sessions generated per user |
| `anomaly_fraction` | 0.05 | Fraction of sessions injected as anomalous |

### Feedback Request Body (`POST /api/feedback`)

```json
{
  "session_id": "U001_S042",
  "user_id": "U001",
  "analyst_label": "true_positive",
  "notes": "Confirmed unusual access pattern"
}
```

`analyst_label` options: `true_positive`, `false_positive`, `needs_review`

---

## 9. Frontend Overview

**Stack:** React 18 + Vite 5, served at `http://localhost:5173`

**API communication:** `axios` client in `src/api/api.js`. All `/api/*` calls are proxied to `http://localhost:8000` via `vite.config.js`.

**Routes and Components:**

| Route | Component | What it shows |
|---|---|---|
| `/` | → redirects to `/dashboard` | |
| `/dashboard` | `RiskDashboard.jsx` | Main overview: user list with risk and trust scores |
| `/sessions` | `SessionTimeline.jsx` | Per-user session timeline with behavioral feature columns |
| `/anomaly` | `AnomalyDistribution.jsx` | Anomaly score histogram and per-user anomaly chart |
| `/trust` | `TrustEvolution.jsx` | Trust score evolution line chart per user |
| `/peers` | `PeerComparison.jsx` | User feature values vs role peer group means |
| `/alerts` | `AlertsFeedback.jsx` | Alert list (warn/restrict sessions) + analyst feedback form |

**Navigation:** `Sidebar.jsx` provides the left-side navigation across all routes. A `selectedUser` state is managed in `App.jsx` and passed as a prop to all components for user-scoped views.

---

## 10. Dependencies

### Backend (`backend/requirements.txt`)

| Package | Version | Purpose |
|---|---|---|
| `fastapi` | ≥0.110.0 | Web framework and REST API server |
| `uvicorn[standard]` | ≥0.29.0 | ASGI server to run FastAPI |
| `scikit-learn` | ≥1.5.0 | Isolation Forest, Gradient Boosting, RobustScaler, calibration, metrics |
| `pandas` | ≥2.2.0 | DataFrame operations, session aggregation |
| `numpy` | ≥1.26.0 | Numerical computing, array operations, percentiles |
| `scipy` | ≥1.13.0 | `gaussian_kde` (KDE), `mahalanobis` distance |
| `faker` | ≥24.0.0 | Generating synthetic resource IDs |
| `joblib` | ≥1.4.0 | Serializing/loading trained ML models |
| `pydantic` | ≥2.7.0 | Request/response data validation for FastAPI |

### Frontend (`frontend/package.json`)

| Package | Version | Purpose |
|---|---|---|
| `react` | ^18.3.1 | UI framework |
| `react-dom` | ^18.3.1 | React DOM rendering |
| `react-router-dom` | ^6.23.0 | Client-side routing between views |
| `recharts` | ^2.12.7 | Charts: line charts, bar charts, area charts, histograms |
| `axios` | ^1.6.8 | HTTP client for all API calls to FastAPI backend |
| `vite` | ^5.2.11 | Dev server and build tool |
| `@vitejs/plugin-react` | ^4.3.0 | Vite plugin for React / JSX support |

---

## 11. Data Model

### Session DataFrame (after full pipeline)

| Column | Type | Description |
|---|---|---|
| `session_id` | str | Unique session identifier (e.g., `U001_S042`) |
| `user_id` | str | User identifier (e.g., `U001`) |
| `role` | str | User role: analyst, developer, admin, hr, finance |
| `department` | str | User department |
| `session_start` | datetime | Timestamp of session start |
| `login_hour` | float | Hour of login (0–23) |
| `session_duration_min` | float | Session length in minutes |
| `files_accessed_count` | int | Number of file access events |
| `download_volume_mb` | float | Total data downloaded (MB) |
| `command_frequency` | float | Commands per minute of session duration |
| `privilege_usage_rate` | float | Fraction of events that are privilege actions |
| `sensitive_access_ratio` | float | Fraction of events accessing high/critical resources |
| `mean_sensitivity` | float | Average resource sensitivity (0–3 numeric) |
| `max_privilege_level` | int | Maximum privilege level seen in session |
| `download_per_file` | float | Average MB per file accessed |
| `off_hours_probability` | float | [0,1] — how atypical the login time is for this user specifically |
| `roll_mean_{feature}` | float | Rolling mean of `{feature}` over last 10 sessions for this user |
| `roll_std_{feature}` | float | Rolling std of `{feature}` over last 10 sessions |
| `z_{feature}` | float | Z-score: (current − rolling mean) / rolling std |
| `user_deviation_score` | float | Mahalanobis distance from user's own behavioral profile |
| `peer_deviation_score` | float | Mahalanobis distance from role peer group profile |
| `user_deviation_score_norm` | float | `user_deviation_score` normalized to [0,1] |
| `peer_deviation_score_norm` | float | `peer_deviation_score` normalized to [0,1] |
| `raw_anomaly_score` | float | Isolation Forest anomaly score (higher = more anomalous) |
| `relative_anomaly_percentile` | float | Percentile rank within the batch (0–100) |
| `anomaly_label` | int | 1 if in top 5% most anomalous, else 0 |
| `temporal_deviation_score` | float | Short vs long window drift composite z-score |
| `temporal_drift_flag` | int | 1 if temporal_deviation_score is in user's own top 5% |
| `pseudo_label` | int | 1=high_risk, 0=low_risk, -1=unlabeled (excluded from training) |
| `pseudo_label_quality` | float | Confidence of the pseudo-label [0,1] |
| `risk_probability` | float | [0,1] — probability of being high-risk (Gradient Boosting output) |
| `prediction_confidence` | float | [0.5,1] — max of P(low_risk) and P(high_risk) |
| `trust_score` | float | [0,1] — current dynamic EMA trust score for this user |
| `trust_trend` | float | Slope of last 5 trust values (positive = improving) |
| `action` | str | Policy decision: `allow`, `warn`, or `restrict` |
| `policy_reason` | str | Human-readable reason string for the policy action |
| `policy_restrict_threshold` | float | Data-derived restrict boundary (stored for transparency) |
| `policy_warn_threshold` | float | Data-derived warn boundary (stored for transparency) |
| `is_anomalous_ground_truth` | bool | True if this session was injected as anomalous (simulation only) |

---

*End of Documentation*
