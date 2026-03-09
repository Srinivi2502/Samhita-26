from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class Staff(db.Model):
    __tablename__ = "staff"
    id            = db.Column(db.Integer, primary_key=True)
    username      = db.Column(db.String(80),  unique=True, nullable=False)
    email         = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role          = db.Column(db.String(20),  nullable=False)
    department    = db.Column(db.String(80))
    is_active     = db.Column(db.Boolean, default=True)
    risk_score    = db.Column(db.Float,   default=0.0)
    flagged       = db.Column(db.Boolean, default=False)
    last_login    = db.Column(db.DateTime)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            "id":         self.id,
            "username":   self.username,
            "email":      self.email,
            "role":       self.role,
            "department": self.department,
            "is_active":  self.is_active,
            "risk_score": self.risk_score,
            "flagged":    self.flagged,
        }

class Patient(db.Model):
    __tablename__ = "patients"
    id                  = db.Column(db.Integer, primary_key=True)
    patient_uid         = db.Column(db.String(20), unique=True, nullable=False)
    first_name          = db.Column(db.String(80))
    last_name           = db.Column(db.String(80))
    date_of_birth       = db.Column(db.Date)
    gender              = db.Column(db.String(10))
    ssn_hash            = db.Column(db.String(256))
    phone_masked        = db.Column(db.String(20))
    email_masked        = db.Column(db.String(120))
    address_masked      = db.Column(db.String(200))
    blood_type          = db.Column(db.String(5))
    diagnosis           = db.Column(db.Text)
    medications         = db.Column(db.Text)
    allergies           = db.Column(db.Text)
    admission_date      = db.Column(db.Date)
    discharge_date      = db.Column(db.Date)
    department          = db.Column(db.String(80))
    attending_doctor_id = db.Column(db.Integer, db.ForeignKey("staff.id"))
    created_at          = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at          = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self, role="clerk"):
        base = {
            "patient_uid":    self.patient_uid,
            "gender":         self.gender,
            "blood_type":     self.blood_type,
            "diagnosis":      self.diagnosis,
            "medications":    self.medications,
            "allergies":      self.allergies,
            "admission_date": str(self.admission_date) if self.admission_date else None,
            "department":     self.department,
        }
        if role in ("doctor", "admin"):
            base.update({
                "first_name":    self.first_name,
                "last_name":     self.last_name,
                "date_of_birth": str(self.date_of_birth) if self.date_of_birth else None,
                "phone":         self.phone_masked,
                "email":         self.email_masked,
            })
        elif role == "nurse":
            base.update({
                "first_name": self.first_name,
                "last_name":  self.last_name,
                "phone":      self.phone_masked,
            })
        return base

class AuditLog(db.Model):
    __tablename__ = "audit_logs"
    id            = db.Column(db.Integer, primary_key=True)
    staff_id      = db.Column(db.Integer, db.ForeignKey("staff.id"), nullable=False)
    action        = db.Column(db.String(50), nullable=False)
    resource      = db.Column(db.String(50))
    resource_id   = db.Column(db.String(50))
    ip_address    = db.Column(db.String(45))
    user_agent    = db.Column(db.String(256))
    status        = db.Column(db.String(10), default="success")
    extra_data    = db.Column(db.Text)
    is_anomalous  = db.Column(db.Boolean, default=False)
    anomaly_score = db.Column(db.Float,   default=0.0)
    timestamp     = db.Column(db.DateTime, default=datetime.utcnow)
    staff         = db.relationship("Staff", backref="audit_logs")

    def to_dict(self):
        return {
            "id":             self.id,
            "staff_id":       self.staff_id,
            "staff_username": self.staff.username if self.staff else None,
            "staff_role":     self.staff.role if self.staff else None,
            "action":         self.action,
            "resource":       self.resource,
            "resource_id":    self.resource_id,
            "ip_address":     self.ip_address,
            "status":         self.status,
            "is_anomalous":   self.is_anomalous,
            "anomaly_score":  self.anomaly_score,
            "timestamp":      self.timestamp.isoformat(),
        }

class AnomalyAlert(db.Model):
    __tablename__ = "anomaly_alerts"
    id            = db.Column(db.Integer, primary_key=True)
    staff_id      = db.Column(db.Integer, db.ForeignKey("staff.id"), nullable=False)
    alert_type    = db.Column(db.String(80))
    severity      = db.Column(db.String(10))
    description   = db.Column(db.Text)
    audit_log_ids = db.Column(db.Text)
    resolved      = db.Column(db.Boolean, default=False)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)
    staff         = db.relationship("Staff")

    def to_dict(self):
        return {
            "id":             self.id,
            "staff_id":       self.staff_id,
            "staff_username": self.staff.username if self.staff else None,
            "alert_type":     self.alert_type,
            "severity":       self.severity,
            "description":    self.description,
            "resolved":       self.resolved,
            "created_at":     self.created_at.isoformat(),
        }