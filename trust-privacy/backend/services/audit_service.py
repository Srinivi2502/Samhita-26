"""
Audit Logging Service
Records every data access event; archives to S3 nightly
"""

import json
import boto3
from datetime import datetime, timedelta
from typing import Optional
from models.models import db, AuditLog
from config import Config


# ─── Core log writer ──────────────────────────────────────────────────────────

def log_action(
    staff_id: int,
    action: str,
    resource: str,
    resource_id: Optional[str] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    status: str = "success",
    extra_data: Optional[dict] = None,
) -> AuditLog:
    """
    Write a single audit log entry to the database.
    Called from both route handlers and RBAC decorators.
    """
    entry = AuditLog(
        staff_id=staff_id,
        action=action,
        resource=resource,
        resource_id=resource_id,
        ip_address=ip_address,
        user_agent=user_agent,
        status=status,
        extra_data=json.dumps(extra_data) if extra_data else None,
        timestamp=datetime.utcnow(),
    )
    db.session.add(entry)
    db.session.commit()
    return entry


# ─── Query helpers ────────────────────────────────────────────────────────────

def get_logs_for_staff(staff_id: int, hours: int = 24) -> list[AuditLog]:
    since = datetime.utcnow() - timedelta(hours=hours)
    return (
        AuditLog.query
        .filter(AuditLog.staff_id == staff_id, AuditLog.timestamp >= since)
        .order_by(AuditLog.timestamp.desc())
        .all()
    )


def get_recent_logs(limit: int = 500) -> list[AuditLog]:
    return (
        AuditLog.query
        .order_by(AuditLog.timestamp.desc())
        .limit(limit)
        .all()
    )


def get_flagged_logs() -> list[AuditLog]:
    return (
        AuditLog.query
        .filter(AuditLog.is_anomalous == True)
        .order_by(AuditLog.timestamp.desc())
        .all()
    )


def get_access_stats(hours: int = 24) -> dict:
    """Aggregate statistics for the analytics dashboard."""
    since = datetime.utcnow() - timedelta(hours=hours)
    logs = AuditLog.query.filter(AuditLog.timestamp >= since).all()

    from collections import Counter
    action_counts  = Counter(l.action for l in logs)
    denied_count   = sum(1 for l in logs if l.status == "denied")
    anomaly_count  = sum(1 for l in logs if l.is_anomalous)
    staff_activity = Counter(l.staff_id for l in logs)

    return {
        "total_events":    len(logs),
        "denied_attempts": denied_count,
        "anomalous_events": anomaly_count,
        "action_breakdown": dict(action_counts),
        "most_active_staff": staff_activity.most_common(10),
        "period_hours": hours,
    }


# ─── Feature extraction for anomaly ML model ─────────────────────────────────

def extract_features_for_staff(staff_id: int, window_hours: int = 1) -> dict:
    """
    Compute behavioral features for a staff member over a rolling window.
    These features feed directly into the anomaly detection model.
    """
    now = datetime.utcnow()
    since = now - timedelta(hours=window_hours)
    logs = (
        AuditLog.query
        .filter(AuditLog.staff_id == staff_id, AuditLog.timestamp >= since)
        .all()
    )

    if not logs:
        return _empty_features(staff_id)

    # Time-based features
    hours = [l.timestamp.hour for l in logs]
    is_off_hours = sum(1 for h in hours if h < 7 or h > 20)

    # Volume features
    view_count   = sum(1 for l in logs if l.action == "VIEW")
    search_count = sum(1 for l in logs if l.action == "SEARCH")
    export_count = sum(1 for l in logs if l.action == "EXPORT")
    delete_count = sum(1 for l in logs if l.action == "DELETE")
    denied_count = sum(1 for l in logs if l.status == "denied")

    # Diversity features
    unique_patients  = len({l.resource_id for l in logs if l.resource == "patient" and l.resource_id})
    unique_resources = len({l.resource for l in logs})

    # Session features
    timestamps = sorted(l.timestamp for l in logs)
    if len(timestamps) > 1:
        intervals = [(timestamps[i+1] - timestamps[i]).seconds for i in range(len(timestamps)-1)]
        avg_interval = sum(intervals) / len(intervals)
        min_interval = min(intervals)
    else:
        avg_interval = 0.0
        min_interval = 0.0

    return {
        "staff_id":         staff_id,
        "window_hours":     window_hours,
        "total_events":     len(logs),
        "view_count":       view_count,
        "search_count":     search_count,
        "export_count":     export_count,
        "delete_count":     delete_count,
        "denied_count":     denied_count,
        "off_hours_events": is_off_hours,
        "unique_patients":  unique_patients,
        "unique_resources": unique_resources,
        "avg_interval_sec": avg_interval,
        "min_interval_sec": min_interval,
        "hour_of_day":      now.hour,
        "day_of_week":      now.weekday(),
    }


def _empty_features(staff_id: int) -> dict:
    return {k: 0 for k in [
        "staff_id", "window_hours", "total_events", "view_count",
        "search_count", "export_count", "delete_count", "denied_count",
        "off_hours_events", "unique_patients", "unique_resources",
        "avg_interval_sec", "min_interval_sec", "hour_of_day", "day_of_week"
    ]}


# ─── S3 archival ─────────────────────────────────────────────────────────────

def archive_logs_to_s3(date_str: str = None) -> bool:
    """
    Export yesterday's audit logs as JSON to S3.
    Call this nightly via cron / AWS Lambda.
    """
    if not date_str:
        yesterday = datetime.utcnow() - timedelta(days=1)
        date_str = yesterday.strftime("%Y-%m-%d")

    start = datetime.strptime(date_str, "%Y-%m-%d")
    end   = start + timedelta(days=1)

    logs = (
        AuditLog.query
        .filter(AuditLog.timestamp >= start, AuditLog.timestamp < end)
        .all()
    )

    payload = json.dumps([l.to_dict() for l in logs], indent=2)
    key = f"audit-logs/{date_str}.json"

    try:
        s3 = boto3.client(
            "s3",
            aws_access_key_id=Config.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=Config.AWS_SECRET_ACCESS_KEY,
            region_name=Config.AWS_REGION,
        )
        s3.put_object(
            Bucket=Config.AWS_S3_BUCKET,
            Key=key,
            Body=payload.encode("utf-8"),
            ServerSideEncryption="AES256",
        )
        return True
    except Exception as e:
        print(f"S3 archive failed: {e}")
        return False
