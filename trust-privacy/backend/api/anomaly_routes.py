from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.models import db, Staff, AnomalyAlert, AuditLog
from datetime import datetime, timedelta

anomaly_bp = Blueprint("anomaly", __name__)

def get_current_staff():
    staff_id = get_jwt_identity()
    return db.session.get(Staff, int(staff_id))

@anomaly_bp.route("/alerts", methods=["GET"])
@jwt_required()
def get_alerts():
    staff = get_current_staff()
    if staff.role != "admin":
        return jsonify({"error": "Admin only"}), 403
    alerts = AnomalyAlert.query.filter_by(
        resolved=False
    ).order_by(AnomalyAlert.created_at.desc()).all()
    return jsonify({
        "alerts": [a.to_dict() for a in alerts],
        "count":  len(alerts)
    })

@anomaly_bp.route("/scan/all", methods=["POST"])
@jwt_required()
def scan_all():
    staff = get_current_staff()
    if staff.role != "admin":
        return jsonify({"error": "Admin only"}), 403

    since     = datetime.utcnow() - timedelta(hours=1)
    all_staff = Staff.query.filter_by(is_active=True).all()
    results   = []

    for member in all_staff:
        logs = AuditLog.query.filter(
            AuditLog.staff_id  == member.id,
            AuditLog.timestamp >= since
        ).all()

        total       = len(logs)
        unique_pats = len({l.resource_id for l in logs if l.resource_id})
        denied      = sum(1 for l in logs if l.status == "denied")
        off_hours   = sum(1 for l in logs if l.timestamp.hour < 7 or l.timestamp.hour > 20)
        exports     = sum(1 for l in logs if l.action == "EXPORT")

        score  = 0.0
        score += min(unique_pats / 50, 0.4)
        score += min(denied      / 10, 0.3)
        score += min(off_hours   / 20, 0.2)
        score += min(exports     / 10, 0.1)

        is_suspicious = score > 0.5 or unique_pats > 30 or denied > 5

        if is_suspicious:
            member.risk_score = round(score, 3)
            member.flagged    = True
            existing = AnomalyAlert.query.filter_by(
                staff_id=member.id, resolved=False
            ).first()
            if not existing:
                alert = AnomalyAlert(
                    staff_id    = member.id,
                    alert_type  = "ml_anomaly",
                    severity    = "high" if score > 0.7 else "medium",
                    description = f"Suspicious: {unique_pats} patients, {denied} denied, {off_hours} off-hours",
                )
                db.session.add(alert)

        results.append({
            "username":     member.username,
            "role":         member.role,
            "risk_score":   round(score, 3),
            "flagged":      is_suspicious,
            "total_events": total,
        })

    db.session.commit()
    return jsonify({"scanned": len(results), "results": results})

@anomaly_bp.route("/alerts/<int:alert_id>/resolve", methods=["PATCH"])
@jwt_required()
def resolve_alert(alert_id):
    staff = get_current_staff()
    if staff.role != "admin":
        return jsonify({"error": "Admin only"}), 403
    alert = db.session.get(AnomalyAlert, alert_id)
    if not alert:
        return jsonify({"error": "Not found"}), 404
    alert.resolved = True
    db.session.commit()
    return jsonify({"message": "Alert resolved"})