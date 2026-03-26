# ThreatSight — Adaptive Insider Threat Detection System

## Requirements

- **Python 3.10+**
- **Node.js 18+** and npm

---

## Quick Start

### 1. Install Backend Dependencies

```powershell
cd "Threat Detector\backend"
pip install -r requirements.txt
```

### 2. Start the Backend (FastAPI)

```powershell
cd "Threat Detector\backend"
uvicorn main:app --reload --port 8000
```

> The backend will run the full ML pipeline on startup (~10–15 seconds).
> API docs available at: http://localhost:8000/docs

### 3. Install & Start the Frontend (Vite + React)

```powershell
cd "Threat Detector\frontend"
npm install
npm run dev
```

> Open: http://localhost:5173

---

## Project Structure

```
Threat Detector/
├── backend/
│   ├── main.py                 # FastAPI app — all API routes
│   ├── pipeline.py             # ML pipeline orchestrator
│   ├── data_ingestion.py       # Synthetic event generation
│   ├── feature_engineering.py  # Session features + z-scores
│   ├── behavioral_modeling.py  # Per-user and peer-group baselines
│   ├── anomaly_detection.py    # Isolation Forest (no hardcoded thresholds)
│   ├── weak_supervision.py     # Pseudo-label generation
│   ├── risk_prediction.py      # GradientBoosting risk model
│   ├── temporal_analysis.py    # Drift + sliding window
│   ├── trust_engine.py         # EMA trust score evolution
│   ├── policy_engine.py        # Adaptive policy decisions
│   ├── evaluation.py           # ROC-AUC, P/R/F1 evaluation
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.jsx             # Router + layout
│   │   ├── index.css           # Dark glassmorphism design system
│   │   ├── api/api.js          # Axios API client
│   │   └── components/
│   │       ├── Sidebar.jsx
│   │       ├── RiskDashboard.jsx
│   │       ├── SessionTimeline.jsx
│   │       ├── AnomalyDistribution.jsx
│   │       ├── TrustEvolution.jsx
│   │       ├── PeerComparison.jsx
│   │       └── AlertsFeedback.jsx
│   ├── index.html
│   ├── vite.config.js
│   └── package.json
└── INSTRUCTIONS.md
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Health check |
| GET | `/api/pipeline/run` | Re-run full ML pipeline |
| GET | `/api/users` | All users with trust + risk |
| GET | `/api/user/{id}/sessions` | Session timeline |
| GET | `/api/user/{id}/anomaly` | Anomaly scores over time |
| GET | `/api/user/{id}/risk` | Risk probability timeline |
| GET | `/api/user/{id}/trust` | Trust score evolution |
| GET | `/api/user/{id}/peer` | Peer group comparison |
| GET | `/api/anomaly/distribution` | Global anomaly histogram |
| GET | `/api/alerts` | High-risk sessions |
| GET | `/api/evaluation` | Model metrics |
| GET | `/api/evaluation/curves` | ROC/PR curve data |
| GET | `/api/drift` | Behavior drift summary |
| POST | `/api/feedback` | Submit analyst feedback |
| GET | `/api/feedback` | List all feedback |

---

## Design Principles

- **No hardcoded thresholds** — all decision boundaries emerge from the data distribution
- **Fully adaptive** — models retrain on new sessions; trust evolves via EMA
- **Weak supervision** — anomaly percentiles used for pseudo-labeling; no manual labels needed
- **Explainable** — feature importances, peer deviations, and Z-scores shown in the UI

---

## Troubleshooting

| Issue | Fix |
|-------|-----|
| `ModuleNotFoundError` | Run `pip install -r requirements.txt` in the backend folder |
| Frontend shows blank page | Ensure backend is running at port 8000 |
| Pipeline takes too long | Reduce `n_sessions` in `/api/pipeline/run` query params |
| Port 5173 in use | Change port in `vite.config.js` |
