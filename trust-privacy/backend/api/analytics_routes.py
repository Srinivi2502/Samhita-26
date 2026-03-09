from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.models import db, Staff, Patient, AuditLog, AnomalyAlert
from collections import Counter
from datetime import datetime, timedelta

analytics_bp = Blueprint("analytics", __name__)

def get_current_staff():
    staff_id = get_jwt_identity()
    return db.session.get(Staff, int(staff_id))

@analytics_bp.route("/overview", methods=["GET"])
@jwt_required()
def overview():
    staff = get_current_staff()
    if staff.role not in ("admin", "doctor", "nurse"):
        return jsonify({"error": "Access denied"}), 403

    total_patients  = Patient.query.count()
    admitted        = Patient.query.filter(
                        Patient.discharge_date == None).count()

    departments = db.session.query(
        Patient.department, db.func.count(Patient.id)
    ).group_by(Patient.department).all()

    return jsonify({
        "total_patients":       total_patients,
        "currently_admitted":   admitted,
        "department_breakdown": {d: c for d, c in departments},
    })

@analytics_bp.route("/security-summary", methods=["GET"])
@jwt_required()
def security_summary():
    staff = get_current_staff()
    if staff.role != "admin":
        return jsonify({"error": "Admin only"}), 403

    active_alerts  = AnomalyAlert.query.filter_by(resolved=False).count()
    critical       = AnomalyAlert.query.filter_by(
                        resolved=False, severity="critical").count()
    flagged_staff  = Staff.query.filter_by(flagged=True).count()
    denied_24h     = AuditLog.query.filter(
                        AuditLog.status == "denied",
                        AuditLog.timestamp >= datetime.utcnow() - timedelta(hours=24)
                     ).count()

    return jsonify({
        "active_alerts":       active_alerts,
        "critical_alerts":     critical,
        "flagged_staff_count": flagged_staff,
        "denied_attempts_24h": denied_24h,
    })

@analytics_bp.route("/diagnoses", methods=["GET"])
@jwt_required()
def diagnoses():
    staff = get_current_staff()
    if staff.role not in ("admin", "doctor"):
        return jsonify({"error": "Access denied"}), 403

    rows = db.session.query(
        Patient.diagnosis, db.func.count(Patient.id).label("count")
    ).group_by(Patient.diagnosis).order_by(db.desc("count")).limit(10).all()

    return jsonify({"diagnoses": [{"diagnosis": d, "count": c} for d, c in rows]}) 
