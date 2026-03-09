"""
AI Anomaly Detection Engine
Detects insider threats using Isolation Forest + rule-based heuristics
"""

import os
import json
import pickle
import numpy as np
import pandas as pd
from datetime import datetime
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline


# ─── Feature columns (must match audit_service.extract_features_for_staff) ───

FEATURE_COLS = [
    "total_events",
    "view_count",
    "search_count",
    "export_count",
    "delete_count",
    "denied_count",
    "off_hours_events",
    "unique_patients",
    "unique_resources",
    "avg_interval_sec",
    "min_interval_sec",
    "hour_of_day",
    "day_of_week",
]

MODEL_PATH  = os.path.join(os.path.dirname(__file__), "anomaly_model.pkl")


# ─── Training ─────────────────────────────────────────────────────────────────

def train_model(df: pd.DataFrame, contamination: float = 0.05) -> Pipeline:
    """
    Train an Isolation Forest on historical audit features.

    df should contain the FEATURE_COLS columns representing
    normal (and some anomalous) behavior windows.
    """
    X = df[FEATURE_COLS].fillna(0)

    pipeline = Pipeline([
        ("scaler", StandardScaler()),
        ("iforest", IsolationForest(
            n_estimators=200,
            contamination=contamination,
            random_state=42,
            n_jobs=-1,
        )),
    ])
    pipeline.fit(X)
    return pipeline


def save_model(pipeline: Pipeline, path: str = MODEL_PATH):
    with open(path, "wb") as f:
        pickle.dump(pipeline, f)
    print(f"Model saved to {path}")


def load_model(path: str = MODEL_PATH) -> Pipeline | None:
    if not os.path.exists(path):
        return None
    with open(path, "rb") as f:
        return pickle.load(f)


# ─── Scoring ──────────────────────────────────────────────────────────────────

def score_features(features: dict, pipeline: Pipeline) -> dict:
    """
    Score a single feature vector.
    Returns anomaly_score (0-1, higher = more anomalous) and is_anomalous flag.
    """
    row = pd.DataFrame([features])[FEATURE_COLS].fillna(0)
    raw_score = pipeline.decision_function(row)[0]   # negative = more anomalous
    prediction = pipeline.predict(row)[0]             # -1 = anomaly, 1 = normal

    # Normalize to 0-1 (Isolation Forest scores typically in [-0.5, 0.5])
    normalized = float(np.clip(1 - (raw_score + 0.5), 0, 1))

    return {
        "anomaly_score": round(normalized, 4),
        "is_anomalous": prediction == -1,
        "raw_score": round(float(raw_score), 4),
    }


# ─── Rule-based heuristics (run alongside ML model) ──────────────────────────

RULE_THRESHOLDS = {
    "bulk_access":     {"unique_patients": 30, "severity": "high"},
    "rapid_fire":      {"min_interval_sec": 2,  "severity": "medium"},   # < 2s between requests
    "excessive_export":{"export_count": 10,     "severity": "high"},
    "off_hours_spike": {"off_hours_events": 20,  "severity": "medium"},
    "denied_probe":    {"denied_count": 5,       "severity": "critical"},
}


def apply_rules(features: dict) -> list[dict]:
    """Return list of triggered rules with their severity."""
    triggered = []

    if features.get("unique_patients", 0) >= RULE_THRESHOLDS["bulk_access"]["unique_patients"]:
        triggered.append({
            "rule": "bulk_access",
            "severity": "high",
            "detail": f"Accessed {features['unique_patients']} unique patients in 1 hour",
        })

    if 0 < features.get("min_interval_sec", 999) < RULE_THRESHOLDS["rapid_fire"]["min_interval_sec"]:
        triggered.append({
            "rule": "rapid_fire",
            "severity": "medium",
            "detail": f"Requests as fast as {features['min_interval_sec']:.1f}s apart — possible automation",
        })

    if features.get("export_count", 0) >= RULE_THRESHOLDS["excessive_export"]["export_count"]:
        triggered.append({
            "rule": "excessive_export",
            "severity": "high",
            "detail": f"{features['export_count']} exports in 1 hour — possible data exfiltration",
        })

    if features.get("off_hours_events", 0) >= RULE_THRESHOLDS["off_hours_spike"]["off_hours_events"]:
        triggered.append({
            "rule": "off_hours_spike",
            "severity": "medium",
            "detail": f"{features['off_hours_events']} actions outside business hours",
        })

    if features.get("denied_count", 0) >= RULE_THRESHOLDS["denied_probe"]["denied_count"]:
        triggered.append({
            "rule": "denied_probe",
            "severity": "critical",
            "detail": f"{features['denied_count']} denied access attempts — possible privilege escalation probe",
        })

    return triggered


# ─── Full analysis pipeline ───────────────────────────────────────────────────

def analyze_staff_behavior(features: dict, pipeline: Pipeline | None = None) -> dict:
    """
    Run both ML scoring and rule checks.
    Returns a unified threat assessment.
    """
    rules_triggered = apply_rules(features)

    ml_result = {"anomaly_score": 0.0, "is_anomalous": False}
    if pipeline:
        ml_result = score_features(features, pipeline)

    # Combined severity
    rule_severities = [r["severity"] for r in rules_triggered]
    severity_order  = ["low", "medium", "high", "critical"]
    max_rule_severity = (
        max(rule_severities, key=lambda s: severity_order.index(s))
        if rule_severities else "none"
    )

    # If ML flags + rules agree → escalate; if only one flags → medium alert
    if ml_result["is_anomalous"] and rules_triggered:
        final_severity = max_rule_severity
    elif ml_result["is_anomalous"]:
        final_severity = "medium"
    elif rules_triggered:
        final_severity = max_rule_severity
    else:
        final_severity = "none"

    return {
        "staff_id":       features.get("staff_id"),
        "timestamp":      datetime.utcnow().isoformat(),
        "ml_score":       ml_result["anomaly_score"],
        "ml_anomalous":   ml_result["is_anomalous"],
        "rules_triggered": rules_triggered,
        "final_severity": final_severity,
        "alert_required": final_severity in ("medium", "high", "critical"),
        "features":       features,
    }


# ─── Generate synthetic training data ────────────────────────────────────────

def generate_training_data(n_normal: int = 1000, n_anomalous: int = 50) -> pd.DataFrame:
    """
    Generate synthetic behavioral data for initial model training.
    Use this to bootstrap the model before real audit data accumulates.
    """
    rng = np.random.default_rng(42)

    def normal_row():
        h = int(rng.integers(8, 18))   # business hours
        return {
            "total_events":     int(rng.integers(1, 30)),
            "view_count":       int(rng.integers(1, 20)),
            "search_count":     int(rng.integers(0, 10)),
            "export_count":     int(rng.integers(0, 2)),
            "delete_count":     int(rng.integers(0, 1)),
            "denied_count":     int(rng.integers(0, 1)),
            "off_hours_events": int(rng.integers(0, 2)),
            "unique_patients":  int(rng.integers(1, 10)),
            "unique_resources": int(rng.integers(1, 4)),
            "avg_interval_sec": float(rng.uniform(30, 300)),
            "min_interval_sec": float(rng.uniform(5, 60)),
            "hour_of_day":      h,
            "day_of_week":      int(rng.integers(0, 5)),
        }

    def anomalous_row():
        scenario = rng.choice(["bulk", "exfil", "probe", "offhours"])
        if scenario == "bulk":
            row = normal_row()
            row.update({"total_events": int(rng.integers(80, 200)),
                        "unique_patients": int(rng.integers(50, 150)),
                        "view_count": int(rng.integers(80, 200))})
        elif scenario == "exfil":
            row = normal_row()
            row.update({"export_count": int(rng.integers(15, 50)),
                        "min_interval_sec": float(rng.uniform(0.5, 2))})
        elif scenario == "probe":
            row = normal_row()
            row.update({"denied_count": int(rng.integers(10, 30)),
                        "unique_resources": int(rng.integers(6, 10))})
        else:  # off-hours
            row = normal_row()
            row.update({"off_hours_events": int(rng.integers(30, 100)),
                        "hour_of_day": int(rng.choice([1, 2, 3, 23]))})
        return row

    normal_data    = [normal_row()    for _ in range(n_normal)]
    anomalous_data = [anomalous_row() for _ in range(n_anomalous)]
    all_data = normal_data + anomalous_data

    df = pd.DataFrame(all_data)
    df["label"] = ["normal"] * n_normal + ["anomalous"] * n_anomalous
    return df


# ─── CLI: train & save the model ─────────────────────────────────────────────

if __name__ == "__main__":
    print("Generating synthetic training data...")
    df = generate_training_data(n_normal=2000, n_anomalous=100)
    print(f"  Rows: {len(df)} | Anomalous: {(df.label == 'anomalous').sum()}")

    print("Training Isolation Forest...")
    pipeline = train_model(df, contamination=0.05)

    save_model(pipeline)

    # Quick self-test
    test_normal = {
        "total_events": 5, "view_count": 5, "search_count": 1,
        "export_count": 0, "delete_count": 0, "denied_count": 0,
        "off_hours_events": 0, "unique_patients": 2, "unique_resources": 1,
        "avg_interval_sec": 120, "min_interval_sec": 30,
        "hour_of_day": 10, "day_of_week": 2,
    }
    test_anomalous = {
        "total_events": 150, "view_count": 140, "search_count": 5,
        "export_count": 20, "delete_count": 0, "denied_count": 8,
        "off_hours_events": 100, "unique_patients": 90, "unique_resources": 4,
        "avg_interval_sec": 1.5, "min_interval_sec": 0.3,
        "hour_of_day": 2, "day_of_week": 6,
    }
    r1 = score_features(test_normal, pipeline)
    r2 = score_features(test_anomalous, pipeline)
    print(f"\nNormal   → score={r1['anomaly_score']:.3f}, anomalous={r1['is_anomalous']}")
    print(f"Anomalous → score={r2['anomaly_score']:.3f}, anomalous={r2['is_anomalous']}")
    print("\nModel ready.")
