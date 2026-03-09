# 🏥 Privacy-Preserving Healthcare Data Analytics System
### with AI-Based Insider Threat Detection

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        CLIENT LAYER                             │
│   Power BI Dashboard  |  Web Frontend  |  Admin Console         │
└──────────────────────────────┬──────────────────────────────────┘
                               │ HTTPS
┌──────────────────────────────▼──────────────────────────────────┐
│                     API GATEWAY (Nginx)                         │
│                     AWS EC2 t2.micro                            │
└──────────────────────────────┬──────────────────────────────────┘
                               │
┌──────────────────────────────▼──────────────────────────────────┐
│                    FLASK BACKEND (Gunicorn)                      │
│                                                                 │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │  Auth Routes │  │Patient Routes│  │   Analytics Routes   │  │
│  │  JWT + Login │  │ RBAC + Privacy│  │ DP-protected stats  │  │
│  └──────────────┘  └──────────────┘  └──────────────────────┘  │
│                                                                 │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │ Audit Routes │  │Anomaly Routes│  │  Background Scheduler│  │
│  │  Log viewer  │  │  ML scoring  │  │  Scan every 15 min  │  │
│  └──────────────┘  └──────────────┘  └──────────────────────┘  │
│                                                                 │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                  SERVICE LAYER                           │   │
│  │  PrivacyService │ RBACService │ AuditService │ MLEngine  │   │
│  └─────────────────────────────────────────────────────────┘   │
└──────────────────────────────┬──────────────────────────────────┘
                               │
          ┌────────────────────┼────────────────────┐
          │                    │                    │
┌─────────▼──────┐   ┌─────────▼──────┐   ┌────────▼───────┐
│ PostgreSQL RDS │   │  ML Model File │   │    AWS S3      │
│ - patients     │   │  (Isolation    │   │  Audit Log     │
│ - audit_logs   │   │   Forest)      │   │  Archival      │
│ - staff        │   └────────────────┘   └────────────────┘
│ - alerts       │
└────────────────┘
```

---

## Workflow: Data Input → Dashboard Insights

```
1. PATIENT ADMITTED
   └─ Clerk enters data → PII masked at ingestion
      → SSN one-way hashed → phone/email masked → address generalized

2. STAFF LOGIN
   └─ JWT issued → role embedded in token
      → RBAC matrix checked on every request

3. DATA ACCESS REQUEST
   └─ Route handler fires require_permission() decorator
      → If denied: 403 + audit log written (status=denied)
      → If allowed: privacy layer applies field filtering by role
         → doctor sees name + masked phone
         → nurse sees name only
         → clerk sees anonymized clinical data only

4. AUDIT LOG WRITTEN
   └─ Every action logged to audit_logs table
      → Background scheduler runs every 15 min
      → extract_features_for_staff() computes behavioral vector
      → Isolation Forest scores the vector
      → Rule-based checks also applied
      → If anomaly detected: AnomalyAlert created, staff.risk_score updated

5. DASHBOARD
   └─ Power BI connects to PostgreSQL views
      → Patient analytics (no PII — age bands, diagnosis counts)
      → Security monitor (access patterns, anomaly timeline)
      → Insider threat leaderboard (risk scores per staff)
      → Audit trail export to S3
```

---

## Role Access Matrix

| Capability | Admin | Doctor | Nurse | Clerk |
|------------|-------|--------|-------|-------|
| View full PII | ✅ | ✅ | Partial | ❌ |
| View masked PII | ✅ | ✅ | ✅ | ❌ |
| View clinical data | ✅ | ✅ | ✅ | ✅ |
| Search all patients | ✅ | ✅ | Dept only | Dept only |
| Update patient records | ✅ | ✅ | ❌ | ❌ |
| Delete records | ✅ | ❌ | ❌ | ❌ |
| Export data | ✅ | ❌ | ❌ | ❌ |
| View audit logs | ✅ | ❌ | ❌ | ❌ |
| View analytics | ✅ | ✅ | ✅ | ❌ |
| Resolve anomaly alerts | ✅ | ❌ | ❌ | ❌ |
| Manage staff | ✅ | ❌ | ❌ | ❌ |

---

## Anomaly Detection Rules

| Rule | Trigger | Severity |
|------|---------|----------|
| Bulk Access | > 30 unique patients in 1 hour | High |
| Rapid Fire | Requests < 2 seconds apart | Medium |
| Excessive Export | > 10 exports in 1 hour | High |
| Off-Hours Spike | > 20 actions outside 7am-8pm | Medium |
| Denied Probe | > 5 access denied attempts | Critical |
| ML Anomaly | Isolation Forest score > 0.7 | Variable |

---

## Project Structure

```
healthcare-privacy-system/
├── backend/
│   ├── app.py                  # Flask app factory
│   ├── config.py               # Configuration (env vars)
│   ├── requirements.txt
│   ├── api/
│   │   ├── auth_routes.py      # Login / JWT
│   │   ├── patient_routes.py   # Patient CRUD + privacy
│   │   ├── analytics_routes.py # Dashboard data endpoints
│   │   ├── audit_routes.py     # Audit log viewer
│   │   └── anomaly_routes.py   # ML scoring + alerts
│   ├── models/
│   │   └── models.py           # SQLAlchemy ORM models
│   └── services/
│       ├── privacy_service.py  # Masking, k-anonymity, DP
│       ├── rbac_service.py     # Permission matrix + decorators
│       └── audit_service.py    # Log writer + feature extractor
│
├── ml/
│   ├── anomaly_detector.py     # Isolation Forest model
│   └── anomaly_model.pkl       # (generated by train)
│
├── database/
│   └── schema.sql              # PostgreSQL DDL + indexes
│
├── scripts/
│   ├── generate_data.py        # Synthetic dataset generator
│   ├── sample_patients.csv     # (generated)
│   └── sample_audit_logs.csv   # (generated, with anomalies)
│
└── docs/
    ├── README.md               # This file
    └── AWS_DEPLOYMENT.md       # Step-by-step AWS setup
```

---

## Quick Start (Local Dev)

```bash
# 1. Clone and enter project
git clone ... && cd healthcare-privacy-system/backend

# 2. Install dependencies
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# 3. Start PostgreSQL (Docker shortcut)
docker run -d --name pg -e POSTGRES_PASSWORD=password \
  -p 5432:5432 postgres:15

# 4. Set env vars
cp .env.example .env   # then edit .env

# 5. Init DB + seed data
python3 -c "from app import create_app; from models.models import db; \
  app=create_app(); app.app_context().push(); db.create_all()"

# 6. Generate sample data
cd ../scripts && python3 generate_data.py && cd ../backend

# 7. Train anomaly model
cd ../ml && python3 anomaly_detector.py && cd ../backend

# 8. Run
flask run --port 5000
```

---

## Key API Endpoints

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | /api/auth/login | None | Get JWT token |
| GET | /api/patients/ | JWT | List patients (RBAC filtered) |
| GET | /api/patients/:uid | JWT | Get patient (privacy applied) |
| PUT | /api/patients/:uid | JWT | Update clinical fields |
| GET | /api/analytics/overview | JWT | Dashboard KPIs |
| GET | /api/analytics/security-summary | JWT | Security panel |
| POST | /api/anomaly/scan/all | Admin | Run ML scan |
| GET | /api/anomaly/alerts | Admin | View all alerts |
| GET | /api/audit/ | Admin | Audit log viewer |

---

## Privacy Techniques Used

1. **Data Masking** — Phone, email, address masked at ingestion
2. **Pseudonymization** — Names replaced with HMAC tokens for lower roles
3. **One-way Hashing** — SSN stored as SHA-256 hash only
4. **Role-based field filtering** — `to_dict(role=...)` limits fields returned
5. **Date generalization** — DOB → age band (e.g. "40-49")
6. **Differential Privacy** — Laplace noise added to aggregate statistics
7. **k-Anonymity check** — Utility function to validate dataset anonymity

---

## Tech Stack Summary

| Component | Technology |
|-----------|-----------|
| Backend | Python 3.11, Flask 3.0 |
| ORM | SQLAlchemy + Flask-SQLAlchemy |
| Auth | JWT (flask-jwt-extended) |
| Database | PostgreSQL 15 (AWS RDS) |
| ML | Scikit-learn Isolation Forest |
| Data Processing | Pandas, NumPy |
| Cloud | AWS EC2 + RDS + S3 |
| Web Server | Nginx + Gunicorn |
| Dashboard | Power BI Desktop |
| Security | RBAC, field masking, AES-256 at rest |
