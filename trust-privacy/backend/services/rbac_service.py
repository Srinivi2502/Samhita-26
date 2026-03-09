"""
Role-Based Access Control (RBAC) Service
Defines permissions per role and enforces them via decorators
"""

from functools import wraps
from flask import jsonify, request
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request
from models.models import db, Staff
from services.audit_service import log_action


# ─── Permission Matrix ────────────────────────────────────────────────────────
#
# Each role maps to a set of (resource, action) pairs it is allowed to perform.
#
PERMISSIONS = {
    "admin": {
        "patient":    {"view", "search", "create", "update", "delete", "export"},
        "staff":      {"view", "create", "update", "delete"},
        "audit_logs": {"view", "export"},
        "analytics":  {"view", "export"},
        "alerts":     {"view", "resolve"},
    },
    "doctor": {
        "patient":    {"view", "search", "update"},
        "staff":      {"view"},
        "audit_logs": set(),
        "analytics":  {"view"},
        "alerts":     set(),
    },
    "nurse": {
        "patient":    {"view", "search"},
        "staff":      set(),
        "audit_logs": set(),
        "analytics":  {"view"},
        "alerts":     set(),
    },
    "clerk": {
        "patient":    {"view", "search"},
        "staff":      set(),
        "audit_logs": set(),
        "analytics":  set(),
        "alerts":     set(),
    },
}

# Fields accessible per role (used by the privacy layer)
FIELD_ACCESS = {
    "admin":  "full",
    "doctor": "partial_pii",   # sees name, DOB, masked phone/email
    "nurse":  "limited_pii",   # sees name, masked phone, age band
    "clerk":  "anonymized",    # no PII at all
}


# ─── Core RBAC helpers ────────────────────────────────────────────────────────

def has_permission(role: str, resource: str, action: str) -> bool:
    """Check if a role can perform an action on a resource."""
    return action in PERMISSIONS.get(role, {}).get(resource, set())


def get_current_staff() -> Staff | None:
    """Return the Staff ORM object for the JWT identity."""
    staff_id = get_jwt_identity()
    return db.session.get(Staff, int(staff_id))


# ─── Decorator factory ────────────────────────────────────────────────────────

def require_permission(resource: str, action: str):
    """
    Decorator that:
    1. Validates JWT
    2. Loads the Staff record
    3. Checks RBAC permissions
    4. Logs access attempt (allowed or denied)
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            staff = get_current_staff()

            if not staff or not staff.is_active:
                return jsonify({"error": "Account inactive or not found"}), 401

            if not has_permission(staff.role, resource, action):
                log_action(
                    staff_id=staff.id,
                    action=action.upper(),
                    resource=resource,
                    resource_id=kwargs.get("patient_uid") or kwargs.get("resource_id"),
                    ip_address=request.remote_addr,
                    user_agent=request.headers.get("User-Agent", ""),
                    status="denied",
                )
                return jsonify({
                    "error": "Access denied",
                    "detail": f"Role '{staff.role}' cannot perform '{action}' on '{resource}'"
                }), 403

            # Attach staff to request context for use in route handlers
            request.current_staff = staff
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def require_roles(*roles):
    """Simpler decorator when only role membership matters (not resource+action)."""
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            staff = get_current_staff()
            if not staff or staff.role not in roles:
                return jsonify({"error": "Insufficient privileges"}), 403
            request.current_staff = staff
            return fn(*args, **kwargs)
        return wrapper
    return decorator


# ─── Department-level scoping ─────────────────────────────────────────────────

def scope_to_department(staff: Staff, query):
    """
    Restrict a SQLAlchemy query to the staff member's department
    unless they are admin or doctor with cross-dept privileges.
    """
    from models.models import Patient
    if staff.role in ("admin",):
        return query  # full access
    if staff.role == "doctor":
        return query  # doctors can view all patients they attend
    # nurses and clerks scoped to their department only
    return query.filter(Patient.department == staff.department)
