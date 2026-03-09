-- ============================================================
-- Healthcare Privacy Analytics System — PostgreSQL Schema
-- ============================================================

-- Enable UUID extension (optional)
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ─────────────────────────────────────────────
-- 1. STAFF (Hospital Users)
-- ─────────────────────────────────────────────
CREATE TABLE staff (
    id              SERIAL PRIMARY KEY,
    username        VARCHAR(80)  UNIQUE NOT NULL,
    email           VARCHAR(120) UNIQUE NOT NULL,
    password_hash   VARCHAR(256) NOT NULL,
    role            VARCHAR(20)  NOT NULL CHECK (role IN ('admin','doctor','nurse','clerk')),
    department      VARCHAR(80),
    is_active       BOOLEAN DEFAULT TRUE,
    risk_score      FLOAT   DEFAULT 0.0,
    flagged         BOOLEAN DEFAULT FALSE,
    last_login      TIMESTAMP,
    created_at      TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_staff_role ON staff(role);
CREATE INDEX idx_staff_department ON staff(department);

-- ─────────────────────────────────────────────
-- 2. PATIENTS
-- ─────────────────────────────────────────────
CREATE TABLE patients (
    id                  SERIAL PRIMARY KEY,
    patient_uid         VARCHAR(20) UNIQUE NOT NULL,   -- Anonymized public ID (PAT-0001)

    -- PII — access controlled by role
    first_name          VARCHAR(80),
    last_name           VARCHAR(80),
    date_of_birth       DATE,
    gender              VARCHAR(10),
    ssn_hash            VARCHAR(256),                  -- One-way hash; NEVER store plain SSN
    phone_masked        VARCHAR(20),                   -- ***-***-1234
    email_masked        VARCHAR(120),                  -- j***@domain.com
    address_masked      VARCHAR(200),                  -- *** City, ST

    -- Clinical data (not PII — shareable in aggregate)
    blood_type          VARCHAR(5),
    diagnosis           TEXT,
    medications         TEXT,
    allergies           TEXT,
    admission_date      DATE,
    discharge_date      DATE,
    department          VARCHAR(80),
    attending_doctor_id INTEGER REFERENCES staff(id) ON DELETE SET NULL,

    created_at  TIMESTAMP DEFAULT NOW(),
    updated_at  TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_patients_department  ON patients(department);
CREATE INDEX idx_patients_admission   ON patients(admission_date);
CREATE INDEX idx_patients_doctor      ON patients(attending_doctor_id);

-- ─────────────────────────────────────────────
-- 3. AUDIT LOGS
-- ─────────────────────────────────────────────
CREATE TABLE audit_logs (
    id              SERIAL PRIMARY KEY,
    staff_id        INTEGER NOT NULL REFERENCES staff(id),
    action          VARCHAR(50) NOT NULL,  -- VIEW | SEARCH | EXPORT | UPDATE | DELETE | LOGIN | LOGOUT
    resource        VARCHAR(50),           -- patient | analytics | auth | report
    resource_id     VARCHAR(50),           -- patient_uid or NULL
    ip_address      VARCHAR(45),
    user_agent      VARCHAR(256),
    status          VARCHAR(10) DEFAULT 'success' CHECK (status IN ('success','denied')),
    extra_data      TEXT,                  -- JSON blob
    is_anomalous    BOOLEAN DEFAULT FALSE,
    anomaly_score   FLOAT   DEFAULT 0.0,
    timestamp       TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_audit_staff_id   ON audit_logs(staff_id);
CREATE INDEX idx_audit_timestamp  ON audit_logs(timestamp);
CREATE INDEX idx_audit_action     ON audit_logs(action);
CREATE INDEX idx_audit_anomalous  ON audit_logs(is_anomalous);
CREATE INDEX idx_audit_status     ON audit_logs(status);

-- Partition by month for large deployments
-- CREATE TABLE audit_logs_2025_01 PARTITION OF audit_logs
--   FOR VALUES FROM ('2025-01-01') TO ('2025-02-01');

-- ─────────────────────────────────────────────
-- 4. ANOMALY ALERTS
-- ─────────────────────────────────────────────
CREATE TABLE anomaly_alerts (
    id              SERIAL PRIMARY KEY,
    staff_id        INTEGER NOT NULL REFERENCES staff(id),
    alert_type      VARCHAR(80),   -- bulk_access | off_hours | role_violation | denied_probe | ml_anomaly
    severity        VARCHAR(10) CHECK (severity IN ('low','medium','high','critical')),
    description     TEXT,
    audit_log_ids   TEXT,          -- JSON array of related audit log IDs
    resolved        BOOLEAN DEFAULT FALSE,
    created_at      TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_alerts_staff_id  ON anomaly_alerts(staff_id);
CREATE INDEX idx_alerts_severity  ON anomaly_alerts(severity);
CREATE INDEX idx_alerts_resolved  ON anomaly_alerts(resolved);

-- ─────────────────────────────────────────────
-- 5. SEED: Sample Staff Accounts
-- ─────────────────────────────────────────────
-- Passwords are hashed in the application layer; these are placeholders.
INSERT INTO staff (username, email, password_hash, role, department) VALUES
  ('admin1',  'admin@hospital.org',  'HASHED_PW', 'admin',  'Administration'),
  ('dr_smith','smith@hospital.org',  'HASHED_PW', 'doctor', 'Cardiology'),
  ('dr_jones','jones@hospital.org',  'HASHED_PW', 'doctor', 'Oncology'),
  ('nurse_1', 'nurse1@hospital.org', 'HASHED_PW', 'nurse',  'Cardiology'),
  ('nurse_2', 'nurse2@hospital.org', 'HASHED_PW', 'nurse',  'Oncology'),
  ('clerk_1', 'clerk1@hospital.org', 'HASHED_PW', 'clerk',  'Administration');
