"""
Sample Healthcare Dataset Generator
Generates realistic (synthetic) patient data and audit logs for testing
"""

import random
import hashlib
from datetime import date, datetime, timedelta
import pandas as pd
import numpy as np

rng = np.random.default_rng(42)
random.seed(42)

# ─── Lookup tables ────────────────────────────────────────────────────────────

FIRST_NAMES = ["James","Maria","Robert","Patricia","John","Jennifer","Michael","Linda",
               "William","Barbara","David","Susan","Richard","Jessica","Joseph","Sarah",
               "Thomas","Karen","Carlos","Lisa","Ana","Mohammed","Priya","Wei","Fatima"]

LAST_NAMES  = ["Smith","Johnson","Williams","Brown","Jones","Garcia","Miller","Davis",
               "Wilson","Anderson","Taylor","Thomas","Jackson","White","Harris","Martin"]

DEPARTMENTS = ["Cardiology","Oncology","Neurology","Orthopedics","Pediatrics",
               "Emergency","Radiology","General Surgery","Psychiatry","ICU"]

DIAGNOSES   = [
    "Type 2 Diabetes Mellitus","Hypertension","Acute Myocardial Infarction",
    "Chronic Kidney Disease","Pneumonia","Appendicitis","Hip Fracture",
    "Breast Cancer Stage II","Major Depressive Disorder","Stroke (Ischemic)",
    "COPD Exacerbation","Urinary Tract Infection","Sepsis","Anxiety Disorder",
    "Osteoarthritis","Atrial Fibrillation","Gastroenteritis","Asthma",
]

MEDICATIONS = [
    "Metformin 500mg", "Lisinopril 10mg", "Atorvastatin 20mg",
    "Amoxicillin 250mg", "Aspirin 81mg", "Omeprazole 20mg",
    "Levothyroxine 50mcg", "Amlodipine 5mg", "Warfarin 5mg",
    "Paracetamol 500mg",
]

BLOOD_TYPES = ["A+","A-","B+","B-","AB+","AB-","O+","O-"]
GENDERS     = ["Male","Female","Non-binary","Prefer not to say"]

ACTIONS     = ["VIEW","SEARCH","EXPORT","UPDATE","LOGIN","LOGOUT","DELETE"]
RESOURCES   = ["patient","analytics","report","auth","staff"]


# ─── Helpers ──────────────────────────────────────────────────────────────────

def rand_date(start_year=1940, end_year=2005) -> date:
    start = date(start_year, 1, 1)
    end   = date(end_year, 12, 31)
    delta = (end - start).days
    return start + timedelta(days=random.randint(0, delta))


def mask_phone(phone: str) -> str:
    return f"***-***-{phone[-4:]}"

def mask_email(email: str) -> str:
    local, domain = email.split("@")
    return f"{local[0]}***@{domain}"

def mask_address(addr: str) -> str:
    parts = addr.split(",")
    return f"*** {','.join(parts[-2:])}" if len(parts) >= 2 else "*** Unknown"

def hash_ssn(ssn: str) -> str:
    return hashlib.sha256(ssn.encode()).hexdigest()


# ─── Patient generator ────────────────────────────────────────────────────────

def generate_patients(n: int = 200) -> pd.DataFrame:
    rows = []
    for i in range(1, n + 1):
        dob         = rand_date()
        first       = random.choice(FIRST_NAMES)
        last        = random.choice(LAST_NAMES)
        phone       = f"{random.randint(200,999)}-{random.randint(100,999)}-{random.randint(1000,9999)}"
        email       = f"{first.lower()}.{last.lower()}{random.randint(1,99)}@email.com"
        ssn         = f"{random.randint(100,999)}-{random.randint(10,99)}-{random.randint(1000,9999)}"
        street      = f"{random.randint(1,999)} {random.choice(['Main','Oak','Elm','Cedar'])} St"
        city        = random.choice(["Springfield","Shelbyville","Ogdenville","North Haverbrook"])
        state       = random.choice(["CA","TX","NY","FL","IL","WA"])
        admit       = rand_date(2023, 2024)
        discharged  = admit + timedelta(days=random.randint(1, 14)) if random.random() > 0.3 else None

        rows.append({
            "patient_uid":      f"PAT-{i:04d}",
            "first_name":       first,
            "last_name":        last,
            "date_of_birth":    str(dob),
            "gender":           random.choice(GENDERS),
            "ssn_hash":         hash_ssn(ssn),
            "phone_masked":     mask_phone(phone),
            "email_masked":     mask_email(email),
            "address_masked":   mask_address(f"{street},{city},{state}"),
            "blood_type":       random.choice(BLOOD_TYPES),
            "diagnosis":        random.choice(DIAGNOSES),
            "medications":      random.choice(MEDICATIONS),
            "allergies":        random.choice(["Penicillin","Sulfa","None","Latex","Aspirin"]),
            "admission_date":   str(admit),
            "discharge_date":   str(discharged) if discharged else None,
            "department":       random.choice(DEPARTMENTS),
            "attending_doctor_id": random.randint(2, 3),
        })
    return pd.DataFrame(rows)


# ─── Audit log generator ──────────────────────────────────────────────────────

def generate_audit_logs(n: int = 2000, staff_ids: list = None) -> pd.DataFrame:
    if not staff_ids:
        staff_ids = list(range(1, 7))

    rows = []
    base_time = datetime.now() - timedelta(days=14)

    for i in range(n):
        staff_id = random.choice(staff_ids)
        # 5% off-hours access (potential anomaly)
        if random.random() < 0.05:
            hour = random.choice([0, 1, 2, 3, 22, 23])
        else:
            hour = random.randint(7, 19)

        ts       = base_time + timedelta(
            minutes=random.randint(0, 14*24*60),
            seconds=random.randint(0, 59)
        )
        ts       = ts.replace(hour=hour)
        action   = random.choices(ACTIONS, weights=[40,20,5,10,5,5,1])[0]
        resource = random.choice(RESOURCES)
        denied   = random.random() < 0.03  # 3% denied

        rows.append({
            "staff_id":     staff_id,
            "action":       action,
            "resource":     resource,
            "resource_id":  f"PAT-{random.randint(1,200):04d}" if resource == "patient" else None,
            "ip_address":   f"192.168.1.{random.randint(2,254)}",
            "status":       "denied" if denied else "success",
            "is_anomalous": False,
            "anomaly_score": 0.0,
            "timestamp":    ts.strftime("%Y-%m-%d %H:%M:%S"),
        })

    # Inject anomalous patterns for staff_id=5 (simulated insider threat)
    threat_base = datetime.now() - timedelta(hours=2)
    for j in range(80):  # Bulk record access
        rows.append({
            "staff_id":    5,
            "action":      "VIEW",
            "resource":    "patient",
            "resource_id": f"PAT-{random.randint(1,200):04d}",
            "ip_address":  "10.0.0.55",
            "status":      "success",
            "is_anomalous": True,
            "anomaly_score": round(random.uniform(0.7, 0.99), 3),
            "timestamp":   (threat_base + timedelta(seconds=j*3)).strftime("%Y-%m-%d %H:%M:%S"),
        })

    return pd.DataFrame(rows)


# ─── Main ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import os
    out_dir = os.path.join(os.path.dirname(__file__), "../scripts")
    os.makedirs(out_dir, exist_ok=True)

    print("Generating 200 patient records...")
    patients = generate_patients(200)
    patients.to_csv(f"{out_dir}/sample_patients.csv", index=False)
    print(f"  ✓ {len(patients)} patients → {out_dir}/sample_patients.csv")

    print("Generating 2000 audit log entries...")
    logs = generate_audit_logs(2000)
    logs.to_csv(f"{out_dir}/sample_audit_logs.csv", index=False)
    print(f"  ✓ {len(logs)} logs → {out_dir}/sample_audit_logs.csv")
    print(f"    (includes {(logs.is_anomalous).sum()} injected anomalous entries for staff_id=5)")

    # Preview
    print("\nPatient sample (first 3 rows):")
    print(patients[["patient_uid","gender","blood_type","diagnosis","department"]].head(3).to_string())

    print("\nAudit log sample (last 5 rows):")
    print(logs[["staff_id","action","resource","status","is_anomalous","timestamp"]].tail(5).to_string())
