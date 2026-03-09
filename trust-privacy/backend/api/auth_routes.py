from datetime import datetime
from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from models.models import db, Staff

auth_bp = Blueprint("auth", __name__)

@auth_bp.route("/login", methods=["POST"])
def login():
    data     = request.get_json()
    username = data.get("username", "").strip()
    password = data.get("password", "")

    staff = Staff.query.filter_by(username=username, is_active=True).first()
    if not staff or not staff.check_password(password):
        return jsonify({"error": "Invalid credentials"}), 401

    staff.last_login = datetime.utcnow()
    db.session.commit()

    token = create_access_token(identity=str(staff.id))
    return jsonify({"access_token": token, "staff": staff.to_dict()})

@auth_bp.route("/me", methods=["GET"])
@jwt_required()
def me():
    staff_id = get_jwt_identity()
    staff    = db.session.get(Staff, int(staff_id))
    if not staff:
        return jsonify({"error": "Not found"}), 404
    return jsonify(staff.to_dict())

@auth_bp.route("/logout", methods=["POST"])
@jwt_required()
def logout():
    return jsonify({"message": "Logged out"}) 
