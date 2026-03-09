from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.models import db, Staff, AuditLog

audit_bp = Blueprint("audit", __name__)

def get_current_staff():
    staff_id = get_jwt_identity()
    return db.session.get(Staff, int(staff_id))

@audit_bp.route("/", methods=["GET"])
@jwt_required()
def list_logs():
    staff = get_current_staff()
    if staff.role != "admin":
        return jsonify({"error": "Admin only"}), 403

    logs = AuditLog.query.order_by(
        AuditLog.timestamp.desc()
    ).limit(100).all()

    return jsonify({
        "logs":  [l.to_dict() for l in logs],
        "total": len(logs)
    })

@audit_bp.route("/flagged", methods=["GET"])
@jwt_required()
def flagged_logs():
    staff = get_current_staff()
    if staff.role != "admin":
        return jsonify({"error": "Admin only"}), 403

    logs = AuditLog.query.filter_by(
        is_anomalous=True
    ).order_by(AuditLog.timestamp.desc()).all()

    return jsonify({
        "flagged_logs": [l.to_dict() for l in logs],
        "count":        len(logs)
    }) 
