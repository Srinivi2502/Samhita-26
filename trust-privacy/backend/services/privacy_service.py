"""
Privacy Layer — Data Anonymization & Masking Service
Handles all PII protection logic
"""

import re
import hashlib
import hmac
import secrets
from datetime import date
from typing import Optional


# A stable secret key for pseudonymization (store in env/KMS in production)
_PSEUDO_KEY = b"replace-with-env-secret-pseudonym-key-32bytes"


# ─── Masking helpers ──────────────────────────────────────────────────────────

def mask_phone(phone: str) -> str:
    """Keep last 4 digits: ***-***-1234"""
    digits = re.sub(r"\D", "", phone or "")
    if len(digits) >= 4:
        return f"***-***-{digits[-4:]}"
    return "***-***-****"


def mask_email(email: str) -> str:
    """j***@example.com"""
    if not email or "@" not in email:
        return "***@***.***"
    local, domain = email.split("@", 1)
    return f"{local[0]}***@{domain}"


def mask_address(address: str) -> str:
    """Keep city/state, hide street: *** City, ST"""
    parts = [p.strip() for p in (address or "").split(",")]
    if len(parts) >= 2:
        return f"*** {', '.join(parts[-2:])}"
    return "*** ****, **"


def mask_ssn(ssn: str) -> str:
    """Never store SSN in plain text; return hash placeholder"""
    return "***-**-****"


# ─── Pseudonymization ─────────────────────────────────────────────────────────

def pseudonymize(value: str) -> str:
    """
    Deterministic pseudonym via HMAC-SHA256.
    Same input always produces the same pseudonym,
    but cannot be reversed without the key.
    """
    token = hmac.new(_PSEUDO_KEY, value.encode(), hashlib.sha256).hexdigest()
    return f"USER-{token[:12].upper()}"


def hash_ssn(ssn: str) -> str:
    """One-way SHA-256 hash of SSN for de-duplication checks."""
    return hashlib.sha256(ssn.encode()).hexdigest()


# ─── Date generalization ──────────────────────────────────────────────────────

def generalize_dob(dob: date, precision: str = "year") -> Optional[str]:
    """
    Reduce date-of-birth specificity.
    precision='year'  → '1985'
    precision='decade' → '1980s'
    """
    if not dob:
        return None
    if precision == "year":
        return str(dob.year)
    if precision == "decade":
        return f"{(dob.year // 10) * 10}s"
    return str(dob)


def compute_age_band(dob: date) -> str:
    """Return age band e.g. '40-49' instead of exact age."""
    if not dob:
        return "Unknown"
    today = date.today()
    age = (today - dob).days // 365
    lower = (age // 10) * 10
    return f"{lower}-{lower + 9}"


# ─── Full record anonymization ────────────────────────────────────────────────

def anonymize_patient_record(record: dict, role: str = "clerk") -> dict:
    """
    Apply privacy transformations based on the requesting role.

    Roles:
      admin  → full access (PII visible, only SSN stays hashed)
      doctor → PII visible but phone/email masked
      nurse  → name visible, phone masked, DOB as age band
      clerk  → all PII removed; only clinical + anonymized fields
    """
    out = dict(record)

    if role == "admin":
        # Full clinical + masked SSN only
        out["ssn"] = mask_ssn(out.get("ssn", ""))
        return out

    if role == "doctor":
        out["ssn"] = mask_ssn(out.get("ssn", ""))
        out["phone"] = mask_phone(out.get("phone", ""))
        out["email"] = mask_email(out.get("email", ""))
        out["address"] = mask_address(out.get("address", ""))
        return out

    if role == "nurse":
        out.pop("ssn", None)
        out.pop("email", None)
        out.pop("address", None)
        out["phone"] = mask_phone(out.get("phone", ""))
        if out.get("date_of_birth"):
            out["age_band"] = compute_age_band(out["date_of_birth"])
        out.pop("date_of_birth", None)
        return out

    # clerk — most restricted
    for field in ("ssn", "phone", "email", "address", "date_of_birth", "first_name", "last_name"):
        out.pop(field, None)
    if record.get("date_of_birth"):
        out["age_band"] = compute_age_band(record["date_of_birth"])
    return out


# ─── Bulk dataset k-anonymity check ──────────────────────────────────────────

def check_k_anonymity(records: list[dict], quasi_identifiers: list[str], k: int = 5) -> dict:
    """
    Check whether the dataset satisfies k-anonymity.
    Returns groups that violate the threshold.
    """
    from collections import Counter
    combos = [
        tuple(r.get(qi, "?") for qi in quasi_identifiers)
        for r in records
    ]
    counts = Counter(combos)
    violations = {str(combo): cnt for combo, cnt in counts.items() if cnt < k}
    return {
        "k": k,
        "total_groups": len(counts),
        "violations": len(violations),
        "violation_groups": violations,
        "satisfies_k_anonymity": len(violations) == 0,
    }


# ─── Differential privacy noise ──────────────────────────────────────────────

def add_laplace_noise(value: float, sensitivity: float = 1.0, epsilon: float = 1.0) -> float:
    """
    Add Laplace noise for differential privacy in aggregate statistics.
    epsilon controls privacy-utility tradeoff (smaller = more private).
    """
    import numpy as np
    scale = sensitivity / epsilon
    return float(value + np.random.laplace(0, scale))


def dp_count(values: list, epsilon: float = 1.0) -> int:
    """Differentially private count."""
    return max(0, round(add_laplace_noise(len(values), 1.0, epsilon)))


def dp_mean(values: list, sensitivity: float = 1.0, epsilon: float = 1.0) -> float:
    """Differentially private mean."""
    if not values:
        return 0.0
    true_mean = sum(values) / len(values)
    return add_laplace_noise(true_mean, sensitivity / len(values), epsilon)
