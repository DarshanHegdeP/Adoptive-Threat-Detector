"""
Data Ingestion Layer
--------------------
Generates synthetic user-entity behavioral events and exposes a CSV loader.
No hardcoded thresholds — all parameters define data distributions only.
"""

import numpy as np
import pandas as pd
from faker import Faker
from datetime import datetime, timedelta
import random

fake = Faker()
Faker.seed(42)
np.random.seed(42)
random.seed(42)

ROLES = ["analyst", "developer", "admin", "hr", "finance"]
DEPARTMENTS = {"analyst": "security", "developer": "engineering", "admin": "it", "hr": "hr", "finance": "finance"}
EVENT_TYPES = ["session_login", "file_access", "file_download", "command_execution", "privilege_action"]
COMMAND_CATEGORIES = ["read", "write", "execute", "network", "system"]

# Per-role behavioral distributions (shape parameters — not thresholds)
ROLE_PROFILES = {
    "analyst":   dict(files_mu=12, files_sd=4,  download_mu=50,  download_sd=20, priv_mu=0.05, priv_sd=0.03, cmd_mu=8,  cmd_sd=3),
    "developer": dict(files_mu=20, files_sd=8,  download_mu=120, download_sd=50, priv_mu=0.10, priv_sd=0.05, cmd_mu=25, cmd_sd=8),
    "admin":     dict(files_mu=5,  files_sd=2,  download_mu=10,  download_sd=5,  priv_mu=0.40, priv_sd=0.10, cmd_mu=40, cmd_sd=15),
    "hr":        dict(files_mu=8,  files_sd=3,  download_mu=20,  download_sd=8,  priv_mu=0.02, priv_sd=0.01, cmd_mu=3,  cmd_sd=1),
    "finance":   dict(files_mu=10, files_sd=3,  download_mu=30,  download_sd=10, priv_mu=0.03, priv_sd=0.02, cmd_mu=5,  cmd_sd=2),
}

# Per-user login-hour distributions (mean, std of Gaussian) — learned statistically
USER_SCHEDULES = {}


def _build_user_catalog(n_users: int = 30) -> pd.DataFrame:
    """Create a stable user catalog with role and schedule."""
    roles = random.choices(ROLES, k=n_users)
    users = []
    for i, role in enumerate(roles):
        uid = f"U{i+1:03d}"
        # Each user has a personal login-hour distribution
        mean_hour = np.random.uniform(7.5, 9.5)
        std_hour  = np.random.uniform(0.5, 1.5)
        USER_SCHEDULES[uid] = (mean_hour, std_hour)
        users.append({
            "user_id":    uid,
            "role":       role,
            "department": DEPARTMENTS[role],
            "login_mean": mean_hour,
            "login_std":  std_hour,
        })
    return pd.DataFrame(users)


USER_CATALOG = _build_user_catalog(30)


def generate_events(
    n_sessions_per_user: int = 60,
    anomaly_fraction: float = 0.05,
    start_date: datetime = datetime(2025, 1, 1),
) -> pd.DataFrame:
    """
    Generate a synthetic event log.

    Parameters
    ----------
    n_sessions_per_user : int
        Number of sessions to generate per user.
    anomaly_fraction : float
        Fraction of sessions that are behaviorally anomalous.
    start_date : datetime
        Starting date for the event timeline.

    Returns
    -------
    pd.DataFrame  with one row per event.
    """
    rows = []
    current_date = start_date

    for _, user in USER_CATALOG.iterrows():
        uid  = user["user_id"]
        role = user["role"]
        prof = ROLE_PROFILES[role]
        mu_h, sd_h = USER_SCHEDULES[uid]

        for s in range(n_sessions_per_user):
            is_anomalous = random.random() < anomaly_fraction

            # Session timestamp
            day_offset = timedelta(days=s)
            if is_anomalous:
                # Anomalous: off-hours login drawn from a different distribution
                login_hour = np.random.normal(mu_h + np.random.choice([-8, 8]), 1.5)
            else:
                login_hour = np.random.normal(mu_h, sd_h)
            login_hour = float(np.clip(login_hour, 0, 23))
            session_dt = current_date + day_offset + timedelta(hours=login_hour)

            # Session-level quantities
            if is_anomalous:
                n_files    = max(0, int(np.random.normal(prof["files_mu"] * 4, prof["files_sd"] * 2)))
                download   = max(0, np.random.normal(prof["download_mu"] * 6, prof["download_sd"] * 3))
                priv_rate  = min(1.0, np.random.normal(prof["priv_mu"] * 5, prof["priv_sd"] * 2))
                cmd_freq   = max(0, int(np.random.normal(prof["cmd_mu"] * 3, prof["cmd_sd"] * 2)))
            else:
                n_files   = max(0, int(np.random.normal(prof["files_mu"], prof["files_sd"])))
                download  = max(0, np.random.normal(prof["download_mu"], prof["download_sd"]))
                priv_rate = min(1.0, max(0, np.random.normal(prof["priv_mu"], prof["priv_sd"])))
                cmd_freq  = max(0, int(np.random.normal(prof["cmd_mu"], prof["cmd_sd"])))

            session_duration = max(5, np.random.normal(240, 60))  # minutes

            # Generate individual events for this session
            n_events = max(1, n_files + cmd_freq + 1)
            for e in range(n_events):
                evt_type = random.choices(
                    EVENT_TYPES,
                    weights=[1, n_files + 1, 1 if download > 50 else 0.2, cmd_freq + 1, max(priv_rate * 10, 0.1)],
                    k=1,
                )[0]

                sensitivity = np.random.choice(
                    ["low", "medium", "high", "critical"],
                    p=[0.5, 0.3, 0.15, 0.05] if not is_anomalous else [0.1, 0.2, 0.4, 0.3],
                )
                rows.append({
                    "user_id":             uid,
                    "role":                role,
                    "department":          DEPARTMENTS[role],
                    "session_id":          f"{uid}_S{s:03d}",
                    "timestamp":           session_dt + timedelta(minutes=e * (session_duration / max(n_events, 1))),
                    "event_type":          evt_type,
                    "resource_id":         fake.uuid4()[:8],
                    "resource_sensitivity": sensitivity,
                    "data_volume_mb":      round(max(0, download / max(n_events, 1)), 3),
                    "command_category":    random.choice(COMMAND_CATEGORIES) if evt_type == "command_execution" else "none",
                    "privilege_level":     min(3, max(0, int(priv_rate * 4))),
                    "login_hour":          round(login_hour, 2),
                    "session_duration_min": round(session_duration, 1),
                    "is_anomalous_ground_truth": is_anomalous,
                })

    df = pd.DataFrame(rows)
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    return df.sort_values("timestamp").reset_index(drop=True)


def load_events_from_csv(path: str) -> pd.DataFrame:
    """Load pre-existing event log from CSV file."""
    df = pd.read_csv(path, parse_dates=["timestamp"])
    required = {"user_id", "role", "session_id", "timestamp", "event_type",
                "resource_sensitivity", "data_volume_mb", "privilege_level"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"CSV missing required columns: {missing}")
    return df


def get_user_catalog() -> pd.DataFrame:
    return USER_CATALOG.copy()


if __name__ == "__main__":
    df = generate_events()
    print(f"Generated {len(df):,} events across {df['user_id'].nunique()} users, "
          f"{df['session_id'].nunique()} sessions.")
    print(df.head(5).to_string())
