## AWS Free Tier Deployment Guide
### Privacy-Preserving Healthcare Analytics System

---

## AWS Services Used (All Free Tier)

| Service | Usage | Free Tier Limit |
|---------|-------|----------------|
| EC2 t2.micro | Flask backend | 750 hrs/month |
| RDS PostgreSQL (db.t3.micro) | Database | 750 hrs/month |
| S3 | Audit log archival | 5 GB storage |
| IAM | Permissions | Free |

---

## Step 1 — Launch EC2 Instance

```bash
# In AWS Console → EC2 → Launch Instance
# - AMI: Ubuntu 22.04 LTS (Free Tier eligible)
# - Instance type: t2.micro
# - Key pair: Create new → download .pem file
# - Security Group rules:
#     SSH   (22)   from Your IP
#     HTTP  (80)   from Anywhere
#     HTTPS (443)  from Anywhere
#     Flask (5000) from Anywhere (dev only)
```

---

## Step 2 — Launch RDS PostgreSQL

```bash
# In AWS Console → RDS → Create Database
# - Engine: PostgreSQL 15
# - Template: Free Tier
# - DB instance: db.t3.micro
# - Storage: 20 GB (gp2)
# - DB name: healthcare_db
# - Master username: postgres
# - Set a strong password
# - VPC: Same as EC2
# - Public access: No (EC2 connects via private IP)
```

---

## Step 3 — Create S3 Bucket for Audit Logs

```bash
# In AWS Console → S3 → Create Bucket
# - Name: healthcare-audit-logs-<your-account-id>
# - Region: us-east-1
# - Block all public access: YES
# - Server-side encryption: AES-256 (SSE-S3)
# - Enable versioning (recommended)
```

---

## Step 4 — Create IAM Role for EC2

```json
// Policy: healthcare-app-policy
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["s3:PutObject", "s3:GetObject", "s3:ListBucket"],
      "Resource": [
        "arn:aws:s3:::healthcare-audit-logs-*",
        "arn:aws:s3:::healthcare-audit-logs-*/*"
      ]
    }
  ]
}
```

Attach this role to your EC2 instance.

---

## Step 5 — SSH into EC2 and Deploy

```bash
# Connect to EC2
chmod 400 your-key.pem
ssh -i your-key.pem ubuntu@<EC2_PUBLIC_IP>

# ── System setup ──────────────────────────────────────
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3.11 python3-pip python3-venv git nginx

# ── Clone your project ────────────────────────────────
git clone https://github.com/YOUR_USERNAME/healthcare-privacy-system.git
cd healthcare-privacy-system/backend

# ── Python environment ────────────────────────────────
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# ── Environment variables ────────────────────────────
cat > .env << EOF
SECRET_KEY=your-strong-secret-key-here
JWT_SECRET_KEY=your-jwt-secret-here
DB_HOST=your-rds-endpoint.rds.amazonaws.com
DB_PORT=5432
DB_NAME=healthcare_db
DB_USER=postgres
DB_PASSWORD=your-rds-password
AWS_S3_BUCKET=healthcare-audit-logs-XXXXX
AWS_REGION=us-east-1
EOF

# ── Initialize database ───────────────────────────────
python3 -c "
from app import create_app
from models.models import db
app = create_app()
with app.app_context():
    db.create_all()
    print('Tables created!')
"

# ── Apply SQL schema extras ───────────────────────────
psql -h $DB_HOST -U postgres -d healthcare_db -f ../database/schema.sql

# ── Train anomaly model ───────────────────────────────
cd ../ml
python3 anomaly_detector.py
cd ../backend

# ── Generate sample data ──────────────────────────────
cd ../scripts
python3 generate_data.py
cd ../backend
```

---

## Step 6 — Run with Gunicorn

```bash
pip install gunicorn

# Test run
gunicorn -w 2 -b 0.0.0.0:5000 "app:create_app()"

# Install as systemd service
sudo tee /etc/systemd/system/healthcare.service > /dev/null << EOF
[Unit]
Description=Healthcare Privacy Analytics API
After=network.target

[Service]
User=ubuntu
WorkingDirectory=/home/ubuntu/healthcare-privacy-system/backend
EnvironmentFile=/home/ubuntu/healthcare-privacy-system/backend/.env
ExecStart=/home/ubuntu/healthcare-privacy-system/backend/venv/bin/gunicorn \
          -w 2 -b 127.0.0.1:5000 "app:create_app()"
Restart=always

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl enable healthcare
sudo systemctl start healthcare
sudo systemctl status healthcare
```

---

## Step 7 — Configure Nginx Reverse Proxy

```nginx
sudo tee /etc/nginx/sites-available/healthcare > /dev/null << 'EOF'
server {
    listen 80;
    server_name YOUR_EC2_PUBLIC_IP;

    location / {
        proxy_pass         http://127.0.0.1:5000;
        proxy_set_header   Host $host;
        proxy_set_header   X-Real-IP $remote_addr;
        proxy_set_header   X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
EOF

sudo ln -s /etc/nginx/sites-available/healthcare /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

---

## Step 8 — Connect Power BI to RDS PostgreSQL

1. In Power BI Desktop → **Get Data** → **PostgreSQL**
2. Enter:
   - Server: `your-rds-endpoint.rds.amazonaws.com`
   - Database: `healthcare_db`
3. Credentials: postgres / your password
4. Select tables: `patients`, `audit_logs`, `anomaly_alerts`, `staff`
5. Recommended tables to import:

| Table | Use in Power BI |
|-------|----------------|
| `patients` (anonymized view) | Patient demographics, diagnosis trends |
| `audit_logs` | Access patterns, hourly heatmap |
| `anomaly_alerts` | Security alerts dashboard |
| `staff` | Risk scores, role breakdown |

6. Create a PostgreSQL view for Power BI:

```sql
-- Anonymized view for Power BI (no PII)
CREATE VIEW pbi_patient_analytics AS
SELECT
    patient_uid,
    gender,
    blood_type,
    diagnosis,
    medications,
    department,
    admission_date,
    discharge_date,
    EXTRACT(YEAR FROM AGE(date_of_birth))::INT AS age,
    CASE
        WHEN EXTRACT(YEAR FROM AGE(date_of_birth)) < 18 THEN '0-17'
        WHEN EXTRACT(YEAR FROM AGE(date_of_birth)) < 30 THEN '18-29'
        WHEN EXTRACT(YEAR FROM AGE(date_of_birth)) < 45 THEN '30-44'
        WHEN EXTRACT(YEAR FROM AGE(date_of_birth)) < 60 THEN '45-59'
        ELSE '60+'
    END AS age_band
FROM patients;

CREATE VIEW pbi_security_dashboard AS
SELECT
    al.timestamp,
    s.username,
    s.role,
    s.department,
    al.action,
    al.resource,
    al.status,
    al.is_anomalous,
    al.anomaly_score,
    al.ip_address
FROM audit_logs al
JOIN staff s ON al.staff_id = s.id;
```

---

## Dashboard Visualizations (Power BI)

### Page 1 — Patient Overview
- **KPI Cards**: Total patients, Currently admitted, Avg stay length
- **Donut Chart**: Gender distribution
- **Bar Chart**: Top 10 diagnoses
- **Treemap**: Patients per department
- **Line Chart**: Admissions over time

### Page 2 — Security Monitor
- **KPI Cards**: Active alerts, Critical alerts, Flagged staff, Denied attempts
- **Heatmap**: Access events by hour × day of week
- **Bar Chart**: Actions per role (VIEW/SEARCH/EXPORT)
- **Table**: Anomalous events (filtered is_anomalous=TRUE)
- **Gauge**: Overall system risk score

### Page 3 — Insider Threat
- **Scatter Plot**: Staff risk_score vs total activity
- **Timeline**: Anomaly alerts over 30 days
- **Stacked Bar**: Denied attempts by department
- **Table**: Top 10 highest-risk staff members

---

## Estimated Monthly AWS Cost (Free Tier Year 1)

| Service | Cost |
|---------|------|
| EC2 t2.micro | **$0** (750 hrs free) |
| RDS db.t3.micro | **$0** (750 hrs free) |
| S3 (< 5 GB) | **$0** |
| Data transfer (< 15 GB) | **$0** |
| **Total** | **~$0/month** |

After free tier expires: ~$25-35/month
