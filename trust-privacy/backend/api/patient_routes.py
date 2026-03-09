from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.models import db, Staff, Patient, AuditLog

patient_bp = Blueprint("patients", __name__)

def get_current_staff():
    staff_id = get_jwt_identity()
    return db.session.get(Staff, int(staff_id))

def log_action(staff_id, action, resource, resource_id=None, status="success"):
    log = AuditLog(
        staff_id=staff_id,
        action=action,
        resource=resource,
        resource_id=resource_id,
        ip_address=request.remote_addr,
        status=status
    )
    db.session.add(log)
    db.session.commit()

@patient_bp.route("/", methods=["GET"])
@jwt_required()
def list_patients():
    staff = get_current_staff()
    if not staff:
        return jsonify({"error": "Unauthorized"}), 401

    patients = Patient.query.all()
    log_action(staff.id, "SEARCH", "patient")

    records = [p.to_dict(role=staff.role) for p in patients]
    return jsonify({"patients": records, "total": len(records), "your_role": staff.role})

@patient_bp.route("/<string:patient_uid>", methods=["GET"])
@jwt_required()
def get_patient(patient_uid):
    staff   = get_current_staff()
    patient = Patient.query.filter_by(patient_uid=patient_uid).first()

    if not patient:
        return jsonify({"error": "Patient not found"}), 404

    log_action(staff.id, "VIEW", "patient", resource_id=patient_uid)

    record = patient.to_dict(role=staff.role)
    return jsonify({
        "patient":      record,
        "access_level": staff.role,
        "note":         f"Data filtered for role: {staff.role}"
    })

@patient_bp.route("/<string:patient_uid>", methods=["PUT"])
@jwt_required()
def update_patient(patient_uid):
    staff = get_current_staff()

    if staff.role not in ("doctor", "admin"):
        log_action(staff.id, "UPDATE", "patient", resource_id=patient_uid, status="denied")
        return jsonify({"error": "Access denied — only doctors and admins can update"}), 403

    patient = Patient.query.filter_by(patient_uid=patient_uid).first()
    if not patient:
        return jsonify({"error": "Patient not found"}), 404

    data = request.get_json()
    allowed = {"diagnosis", "medications", "allergies", "discharge_date"}
    for field in allowed:
        if field in data:
            setattr(patient, field, data[field])

    db.session.commit()
    log_action(staff.id, "UPDATE", "patient", resource_id=patient_uid)
    return jsonify({"message": "Patient updated successfully"}) 
