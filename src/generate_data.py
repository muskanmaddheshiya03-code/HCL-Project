"""Deterministic generator for Project 14: Hospital Admissions and Bed Occupancy.

Generates a realistic 2025 hospital admissions raw CSV (~9,500+ stays) across
6 departments (200 licensed beds, 12 wards) with seasonal surges and explicitly
seeded test cases:
- Same-day discharges (LOS = 0)
- Active open inpatients (NULL discharge_date, status='Admitted' at 2025-12-31)
- Anomalous missing discharge dates (stale/discharged rows missing discharge_date)
- Patient-level and bed-level overlapping stays
- Mixed date formats (YYYY-MM-DD, DD/MM/YYYY, MM-DD-YYYY, YYYY/MM/DD HH:MM:SS)
- Inverted dates (discharge_date < admission_date)
- Exact duplicate rows, whitespace/casing noise, unparseable dates, future dates
"""

from __future__ import annotations

import os
import random
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = BASE_DIR / "data" / "raw"

REPORTING_START = date(2025, 1, 1)
REPORTING_END = date(2025, 12, 31)

DEPARTMENTS = [
    {
        "department_id": "DEPT-GM",
        "department_name": "General Medicine",
        "clinical_division": "Medical",
        "target_occupancy_pct": 85.0,
        "wards": [
            ("GM-Ward-A", "General", "East Wing", 30),
            ("GM-Ward-B", "General", "East Wing", 25),
        ],
        "alos_mean": 4.6,
        "same_day_prob": 0.04,
        "daily_rate_usd": 1450,
    },
    {
        "department_id": "DEPT-CARD",
        "department_name": "Cardiology",
        "clinical_division": "Medical",
        "target_occupancy_pct": 85.0,
        "wards": [
            ("CARD-Ward", "Telemetry", "North Wing", 23),
            ("CCU-StepDown", "Telemetry", "North Wing", 12),
        ],
        "alos_mean": 4.9,
        "same_day_prob": 0.06,
        "daily_rate_usd": 2250,
    },
    {
        "department_id": "DEPT-ORTH",
        "department_name": "Orthopedics",
        "clinical_division": "Surgical",
        "target_occupancy_pct": 85.0,
        "wards": [
            ("ORTH-Ward-1", "Surgical", "South Wing", 18),
            ("ORTH-Ward-2", "Surgical", "South Wing", 12),
        ],
        "alos_mean": 4.2,
        "same_day_prob": 0.05,
        "daily_rate_usd": 2100,
    },
    {
        "department_id": "DEPT-ED",
        "department_name": "Emergency & Trauma",
        "clinical_division": "Acute",
        "target_occupancy_pct": 85.0,
        "wards": [
            ("ED-Obs-Unit", "Observation", "West Wing", 16),
            ("Trauma-Ward", "Surgical", "West Wing", 14),
        ],
        "alos_mean": 2.6,
        "same_day_prob": 0.22,
        "daily_rate_usd": 1950,
    },
    {
        "department_id": "DEPT-PEDS",
        "department_name": "Pediatrics & Maternity",
        "clinical_division": "Women & Child",
        "target_occupancy_pct": 85.0,
        "wards": [
            ("PEDS-Ward", "Pediatric", "Central Wing", 16),
            ("MAT-Ward", "Maternity", "Central Wing", 14),
        ],
        "alos_mean": 3.1,
        "same_day_prob": 0.07,
        "daily_rate_usd": 1650,
    },
    {
        "department_id": "DEPT-ICU",
        "department_name": "ICU / Critical Care",
        "clinical_division": "Critical Care",
        "target_occupancy_pct": 85.0,
        "wards": [
            ("MICU", "ICU", "Tower Level 3", 10),
            ("SICU", "ICU", "Tower Level 3", 10),
        ],
        "alos_mean": 6.4,
        "same_day_prob": 0.01,
        "daily_rate_usd": 4200,
    },
]

DIAGNOSES = {
    "DEPT-GM": [
        ("J18.9", "Community-Acquired Pneumonia", "Respiratory", "High"),
        ("E11.9", "Type 2 Diabetes w/ Hyperglycemia", "Endocrine", "Moderate"),
        ("N39.0", "Urinary Tract Infection", "Renal", "Low"),
        ("A41.9", "Sepsis, Unspecified Organism", "Infectious", "Critical"),
        ("K52.9", "Acute Gastroenteritis", "Gastrointestinal", "Low"),
    ],
    "DEPT-CARD": [
        ("I21.9", "Acute Myocardial Infarction", "Cardiovascular", "Critical"),
        ("I50.9", "Congestive Heart Failure", "Cardiovascular", "High"),
        ("I48.9", "Atrial Fibrillation", "Cardiovascular", "Moderate"),
        ("I10", "Hypertensive Crisis", "Cardiovascular", "Moderate"),
        ("I20.0", "Unstable Angina", "Cardiovascular", "High"),
    ],
    "DEPT-ORTH": [
        ("S72.0", "Femoral Neck Fracture", "Musculoskeletal", "High"),
        ("M17.1", "Primary Knee Osteoarthritis (TKR)", "Musculoskeletal", "Moderate"),
        ("M16.1", "Primary Hip Osteoarthritis (THR)", "Musculoskeletal", "Moderate"),
        ("S82.2", "Tibial Shaft Fracture", "Musculoskeletal", "Moderate"),
        ("M51.2", "Lumbar Disc Herniation", "Musculoskeletal", "Low"),
    ],
    "DEPT-ED": [
        ("S06.0", "Concussion / Closed Head Injury", "Trauma", "Moderate"),
        ("R07.9", "Acute Chest Pain Observation", "Acute Observation", "Moderate"),
        ("T14.9", "Multi-Trauma Injury", "Trauma", "Critical"),
        ("R10.9", "Acute Abdominal Pain", "Acute Observation", "Low"),
        ("J45.9", "Acute Asthma Exacerbation", "Respiratory", "Moderate"),
    ],
    "DEPT-PEDS": [
        ("O80", "Normal Vaginal Delivery", "Maternity", "Low"),
        ("O82", "Cesarean Section Delivery", "Maternity", "Moderate"),
        ("J21.9", "Acute Bronchiolitis (Pediatric)", "Respiratory", "Moderate"),
        ("P59.9", "Neonatal Jaundice", "Neonatal", "Low"),
        ("J03.9", "Acute Pediatric Tonsillitis", "Respiratory", "Low"),
    ],
    "DEPT-ICU": [
        ("J96.0", "Acute Respiratory Failure", "Critical Care", "Critical"),
        ("R57.0", "Cardiogenic Shock", "Critical Care", "Critical"),
        ("I63.9", "Acute Ischemic Stroke", "Neurological", "Critical"),
        ("K92.2", "Massive GI Hemorrhage", "Gastrointestinal", "Critical"),
        ("N17.9", "Acute Kidney Injury", "Renal", "High"),
    ],
}


def build_bed_catalog() -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Return authoritative department and ward-bed reference DataFrames."""
    dept_rows = []
    bed_rows = []
    for dept in DEPARTMENTS:
        total_beds = sum(w[3] for w in dept["wards"])
        dept_rows.append(
            {
                "department_id": dept["department_id"],
                "department_name": dept["department_name"],
                "clinical_division": dept["clinical_division"],
                "licensed_beds": total_beds,
                "target_occupancy_pct": dept["target_occupancy_pct"],
            }
        )
        bed_seq = 1
        for ward_name, bed_type, wing, count in dept["wards"]:
            prefix = dept["department_id"].replace("DEPT-", "")
            for _ in range(count):
                bed_rows.append(
                    {
                        "bed_id": f"{prefix}-B{bed_seq:03d}",
                        "ward_name": ward_name,
                        "department_id": dept["department_id"],
                        "department_name": dept["department_name"],
                        "bed_type": bed_type,
                        "wing": wing,
                    }
                )
                bed_seq += 1
    return pd.DataFrame(dept_rows), pd.DataFrame(bed_rows)


def seasonal_load_multiplier(d: date, dept_id: str) -> float:
    """Return seasonal admission pressure multiplier by month and department."""
    month = d.month
    # Strong winter respiratory/ICU/General Medicine surge (Jan, Feb, Nov, Dec)
    # and peak surgical/cardiac demand in Mar, Oct, Dec
    base_by_month = {
        1: 1.18,
        2: 1.14,
        3: 1.04,
        4: 0.94,
        5: 0.92,
        6: 0.90,
        7: 0.91,
        8: 0.93,
        9: 0.98,
        10: 1.07,
        11: 1.16,
        12: 1.21,
    }[month]

    # Add targeted mid-month / winter surge spikes to guarantee clear peak-load days (>=85%, >=95%)
    surge_boost = 0.0
    if date(2025, 1, 13) <= d <= date(2025, 1, 24):
        surge_boost += 0.20
    elif date(2025, 2, 10) <= d <= date(2025, 2, 16):
        surge_boost += 0.16
    elif date(2025, 11, 17) <= d <= date(2025, 11, 25):
        surge_boost += 0.18
    elif date(2025, 12, 8) <= d <= date(2025, 12, 22):
        surge_boost += 0.22

    if dept_id == "DEPT-ED" and month in (6, 7, 8):
        base_by_month += 0.12
    if dept_id == "DEPT-ORTH" and month in (3, 4, 9, 10):
        base_by_month += 0.08
    if dept_id == "DEPT-ICU" and month in (1, 2, 11, 12):
        base_by_month += 0.10

    # Mild weekday/weekend elective variation
    if d.weekday() >= 5 and dept_id in ("DEPT-ORTH", "DEPT-CARD"):
        base_by_month *= 0.78

    return base_by_month + surge_boost


def format_date_varied(d: date, rng: random.Random) -> str:
    """Format a date using occasional realistic EHR mixed date strings."""
    roll = rng.random()
    if roll < 0.84:
        return d.strftime("%Y-%m-%d")
    if roll < 0.91:
        return d.strftime("%d/%m/%Y")
    if roll < 0.96:
        return d.strftime("%m-%d-%Y")
    hour = rng.randint(6, 22)
    minute = rng.choice([0, 15, 30, 45])
    return f"{d.strftime('%Y/%m/%d')} {hour:02d}:{minute:02d}:00"


def generate_raw_admissions(seed: int = 42) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Generate deterministic raw admissions dataset and reference dimensions."""
    rng = random.Random(seed)
    np_rng = np.random.default_rng(seed)

    dept_df, bed_df = build_bed_catalog()
    beds_by_dept: Dict[str, List[Dict[str, str]]] = {}
    for dept_id, grp in bed_df.groupby("department_id"):
        beds_by_dept[dept_id] = grp.to_dict("records")

    # Track when each bed becomes free: bed_id -> next_free_date
    bed_free_on: Dict[str, date] = {b["bed_id"]: REPORTING_START for b in bed_df.to_dict("records")}

    # Pre-generate 4,200 unique patients
    patients = []
    genders = ["Female", "Male", "Other"]
    insurances = ["Medicare", "Private", "Medicaid", "Self-Pay"]
    for idx in range(1, 4201):
        age = int(np.clip(np_rng.normal(50, 22), 0, 95))
        patients.append(
            {
                "patient_id": f"PAT-{idx:05d}",
                "age": age,
                "gender": rng.choices(genders, weights=[0.51, 0.48, 0.01], k=1)[0],
                "insurance_type": rng.choices(insurances, weights=[0.34, 0.41, 0.17, 0.08], k=1)[0],
            }
        )

    # Track when each patient is next available to avoid accidental overlaps
    patient_free_on: Dict[str, date] = {p["patient_id"]: REPORTING_START for p in patients}

    admission_types = ["Emergency", "Elective", "Urgent", "Transfer"]
    rows: List[Dict[str, object]] = []
    adm_counter = 1

    # Simulate day-by-day admissions across 2025
    cur_day = REPORTING_START
    while cur_day <= REPORTING_END:
        for dept in DEPARTMENTS:
            dept_id = dept["department_id"]
            dept_beds = beds_by_dept[dept_id]
            cap = len(dept_beds)
            mult = seasonal_load_multiplier(cur_day, dept_id)

            # Target daily occupancy rate ~ 0.72 * mult (clipped at 0.99)
            target_occ = min(0.99, 0.72 * mult)
            currently_occupied = sum(1 for b in dept_beds if bed_free_on[b["bed_id"]] > cur_day)
            target_beds = int(round(cap * target_occ))
            available_beds = [b for b in dept_beds if bed_free_on[b["bed_id"]] <= cur_day]

            # Add normal overnight admissions up to target capacity + same-day cases
            needed = max(0, target_beds - currently_occupied)
            # Also allow occasional turnover admissions when beds open
            new_overnight = min(len(available_beds), needed)
            rng.shuffle(available_beds)
            chosen_beds = available_beds[:new_overnight]

            # Plus 0..2 same-day discharges (observation/day-case) on busy days
            same_day_count = int(np_rng.poisson(cap * dept["same_day_prob"] * 0.45))
            free_for_sameday = available_beds[new_overnight:]

            stay_specs: List[Tuple[Dict[str, str], bool]] = [(b, False) for b in chosen_beds]
            for idx_sd in range(min(same_day_count, len(free_for_sameday))):
                stay_specs.append((free_for_sameday[idx_sd], True))

            for bed_rec, is_same_day in stay_specs:
                # Pick an available patient (peds bias for Pediatrics & Maternity)
                for _attempt in range(25):
                    p = rng.choice(patients)
                    if dept_id == "DEPT-PEDS" and p["age"] > 42:
                        continue
                    if dept_id != "DEPT-PEDS" and p["age"] < 14:
                        continue
                    if patient_free_on[p["patient_id"]] <= cur_day:
                        break
                else:
                    continue

                if is_same_day:
                    los = 0
                else:
                    # Gamma/Lognormal-like positive LOS centered near dept alos_mean
                    raw_los = max(1, int(round(np_rng.exponential(dept["alos_mean"] - 0.6) + 1)))
                    los = min(raw_los, 28)

                discharge_dt = cur_day + timedelta(days=los)
                # Active inpatient if admitted in late Dec and stay extends past 2025-12-31
                if discharge_dt > REPORTING_END and cur_day >= date(2025, 11, 20):
                    discharge_str = ""
                    discharge_status = "Admitted"
                    bed_free_on[bed_rec["bed_id"]] = date(2026, 1, 15)
                    patient_free_on[p["patient_id"]] = date(2026, 1, 15)
                    effective_los_charge = (REPORTING_END - cur_day).days + 1
                else:
                    if discharge_dt > REPORTING_END:
                        discharge_dt = REPORTING_END
                        los = (discharge_dt - cur_day).days
                    discharge_str = format_date_varied(discharge_dt, rng)
                    if los == 0:
                        discharge_status = "Discharged - Same Day"
                        bed_free_on[bed_rec["bed_id"]] = cur_day + timedelta(days=1)
                        patient_free_on[p["patient_id"]] = cur_day + timedelta(days=1)
                        effective_los_charge = 1
                    else:
                        discharge_status = rng.choices(
                            ["Discharged", "Transferred", "AMA"], weights=[0.93, 0.05, 0.02], k=1
                        )[0]
                        bed_free_on[bed_rec["bed_id"]] = discharge_dt
                        patient_free_on[p["patient_id"]] = discharge_dt + timedelta(days=1)
                        effective_los_charge = los

                diag_code, diag_name, icd_cat, sev = rng.choice(DIAGNOSES[dept_id])
                if dept_id == "DEPT-ED":
                    adm_type = rng.choices(admission_types, weights=[0.82, 0.02, 0.14, 0.02], k=1)[0]
                elif dept_id == "DEPT-ORTH":
                    adm_type = rng.choices(admission_types, weights=[0.22, 0.58, 0.16, 0.04], k=1)[0]
                elif dept_id == "DEPT-ICU":
                    adm_type = rng.choices(admission_types, weights=[0.52, 0.06, 0.24, 0.18], k=1)[0]
                else:
                    adm_type = rng.choices(admission_types, weights=[0.46, 0.30, 0.18, 0.06], k=1)[0]

                # Slight realistic noise in department text casing for ~3% of rows
                dept_text = dept["department_name"]
                if rng.random() < 0.03:
                    dept_text = rng.choice([dept_text.upper(), f" {dept_text.lower()} ", f"{dept_text}  "])

                charge = round(
                    effective_los_charge * dept["daily_rate_usd"] * rng.uniform(0.85, 1.25), 2
                )

                rows.append(
                    {
                        "admission_id": f"ADM-{adm_counter:06d}",
                        "patient_id": p["patient_id"],
                        "patient_age": p["age"],
                        "patient_gender": p["gender"],
                        "insurance_type": p["insurance_type"],
                        "department_name": dept_text,
                        "ward_name": bed_rec["ward_name"],
                        "bed_id": bed_rec["bed_id"],
                        "admission_date": format_date_varied(cur_day, rng),
                        "discharge_date": discharge_str,
                        "admission_type": adm_type,
                        "discharge_status": discharge_status,
                        "diagnosis_code": diag_code,
                        "diagnosis_name": diag_name,
                        "icd_category": icd_cat,
                        "severity_tier": sev,
                        "total_charge_usd": charge,
                    }
                )
                adm_counter += 1

        cur_day += timedelta(days=1)

    # ------------------------------------------------------------------
    # Inject deterministic edge-case test records for data quality audit
    # ------------------------------------------------------------------
    base_count = len(rows)

    def next_id() -> str:
        nonlocal adm_counter
        val = f"ADM-{adm_counter:06d}"
        adm_counter += 1
        return val

    # 1. Explicit Same-Day Discharges (5 extra guaranteed known records)
    for i in range(5):
        d_sd = date(2025, 3 + i, 15)
        rows.append(
            {
                "admission_id": next_id(),
                "patient_id": f"PAT-9000{i+1}",
                "patient_age": 38 + i * 5,
                "patient_gender": "Female" if i % 2 == 0 else "Male",
                "insurance_type": "Private",
                "department_name": "Emergency & Trauma",
                "ward_name": "ED-Obs-Unit",
                "bed_id": f"ED-B00{i+1}",
                "admission_date": d_sd.strftime("%Y-%m-%d"),
                "discharge_date": d_sd.strftime("%Y-%m-%d"),
                "admission_type": "Emergency",
                "discharge_status": "Discharged - Same Day",
                "diagnosis_code": "R07.9",
                "diagnosis_name": "Acute Chest Pain Observation",
                "icd_category": "Acute Observation",
                "severity_tier": "Moderate",
                "total_charge_usd": 1890.00,
            }
        )

    # 2. Stale / Anomalous Missing Discharge Dates (8 rows from Feb-Aug marked Discharged)
    for i in range(8):
        d_bad = date(2025, 2 + (i % 6), 5 + i)
        rows.append(
            {
                "admission_id": next_id(),
                "patient_id": f"PAT-9010{i+1}",
                "patient_age": 61,
                "patient_gender": "Male",
                "insurance_type": "Medicare",
                "department_name": "General Medicine",
                "ward_name": "GM-Ward-A",
                "bed_id": "GM-B001",
                "admission_date": d_bad.strftime("%Y-%m-%d"),
                "discharge_date": "",
                "admission_type": "Emergency",
                "discharge_status": "Discharged",
                "diagnosis_code": "J18.9",
                "diagnosis_name": "Community-Acquired Pneumonia",
                "icd_category": "Respiratory",
                "severity_tier": "High",
                "total_charge_usd": 4500.00,
            }
        )

    # 3. Patient-level Overlapping Stays (6 pairs = 12 rows: 3 duplicate-overlap, 3 cross-dept concurrent)
    for i in range(3):
        # Erroneous duplicate overlapping stay for same patient in same dept
        p_id = f"PAT-9020{i+1}"
        d1 = date(2025, 4 + i, 10)
        rows.append(
            {
                "admission_id": next_id(),
                "patient_id": p_id,
                "patient_age": 54,
                "patient_gender": "Female",
                "insurance_type": "Private",
                "department_name": "Cardiology",
                "ward_name": "CARD-Ward",
                "bed_id": "CARD-B003",
                "admission_date": d1.strftime("%Y-%m-%d"),
                "discharge_date": (d1 + timedelta(days=5)).strftime("%Y-%m-%d"),
                "admission_type": "Urgent",
                "discharge_status": "Discharged",
                "diagnosis_code": "I48.9",
                "diagnosis_name": "Atrial Fibrillation",
                "icd_category": "Cardiovascular",
                "severity_tier": "Moderate",
                "total_charge_usd": 11250.00,
            }
        )
        rows.append(
            {
                "admission_id": next_id(),
                "patient_id": p_id,
                "patient_age": 54,
                "patient_gender": "Female",
                "insurance_type": "Private",
                "department_name": "Cardiology",
                "ward_name": "CARD-Ward",
                "bed_id": "CARD-B004",
                "admission_date": (d1 + timedelta(days=2)).strftime("%Y-%m-%d"),
                "discharge_date": (d1 + timedelta(days=6)).strftime("%Y-%m-%d"),
                "admission_type": "Urgent",
                "discharge_status": "Discharged",
                "diagnosis_code": "I48.9",
                "diagnosis_name": "Atrial Fibrillation",
                "icd_category": "Cardiovascular",
                "severity_tier": "Moderate",
                "total_charge_usd": 9000.00,
            }
        )

    for i in range(3):
        # Cross-department transfer overlap (flagged for audit, both stays valid clinically)
        p_id = f"PAT-9030{i+1}"
        d1 = date(2025, 6 + i, 12)
        rows.append(
            {
                "admission_id": next_id(),
                "patient_id": p_id,
                "patient_age": 68,
                "patient_gender": "Male",
                "insurance_type": "Medicare",
                "department_name": "Emergency & Trauma",
                "ward_name": "Trauma-Ward",
                "bed_id": "ED-B020",
                "admission_date": d1.strftime("%Y-%m-%d"),
                "discharge_date": (d1 + timedelta(days=3)).strftime("%Y-%m-%d"),
                "admission_type": "Emergency",
                "discharge_status": "Transferred",
                "diagnosis_code": "T14.9",
                "diagnosis_name": "Multi-Trauma Injury",
                "icd_category": "Trauma",
                "severity_tier": "Critical",
                "total_charge_usd": 5850.00,
            }
        )
        rows.append(
            {
                "admission_id": next_id(),
                "patient_id": p_id,
                "patient_age": 68,
                "patient_gender": "Male",
                "insurance_type": "Medicare",
                "department_name": "ICU / Critical Care",
                "ward_name": "SICU",
                "bed_id": "ICU-B012",
                "admission_date": (d1 + timedelta(days=2)).strftime("%Y-%m-%d"),
                "discharge_date": (d1 + timedelta(days=7)).strftime("%Y-%m-%d"),
                "admission_type": "Transfer",
                "discharge_status": "Discharged",
                "diagnosis_code": "J96.0",
                "diagnosis_name": "Acute Respiratory Failure",
                "icd_category": "Critical Care",
                "severity_tier": "Critical",
                "total_charge_usd": 21000.00,
            }
        )

    # 4. Bed-level Overlapping Stays (4 explicit double-booked bed pairs)
    for i in range(4):
        d_bed = date(2025, 5 + i, 18)
        bed_code = f"ORTH-B00{i+1}"
        rows.append(
            {
                "admission_id": next_id(),
                "patient_id": f"PAT-9040{i*2+1}",
                "patient_age": 49,
                "patient_gender": "Male",
                "insurance_type": "Private",
                "department_name": "Orthopedics",
                "ward_name": "ORTH-Ward-1",
                "bed_id": bed_code,
                "admission_date": d_bed.strftime("%Y-%m-%d"),
                "discharge_date": (d_bed + timedelta(days=4)).strftime("%Y-%m-%d"),
                "admission_type": "Elective",
                "discharge_status": "Discharged",
                "diagnosis_code": "M17.1",
                "diagnosis_name": "Primary Knee Osteoarthritis (TKR)",
                "icd_category": "Musculoskeletal",
                "severity_tier": "Moderate",
                "total_charge_usd": 8400.00,
            }
        )
        rows.append(
            {
                "admission_id": next_id(),
                "patient_id": f"PAT-9040{i*2+2}",
                "patient_age": 57,
                "patient_gender": "Female",
                "insurance_type": "Medicare",
                "department_name": "Orthopedics",
                "ward_name": "ORTH-Ward-1",
                "bed_id": bed_code,
                "admission_date": (d_bed + timedelta(days=1)).strftime("%Y-%m-%d"),
                "discharge_date": (d_bed + timedelta(days=5)).strftime("%Y-%m-%d"),
                "admission_type": "Elective",
                "discharge_status": "Discharged",
                "diagnosis_code": "M16.1",
                "diagnosis_name": "Primary Hip Osteoarthritis (THR)",
                "icd_category": "Musculoskeletal",
                "severity_tier": "Moderate",
                "total_charge_usd": 8400.00,
            }
        )

    # 5. Inverted Dates (Negative LOS) - 9 rows
    for i in range(9):
        d_inv = date(2025, 3 + i, 20)
        rows.append(
            {
                "admission_id": next_id(),
                "patient_id": f"PAT-9050{i+1}",
                "patient_age": 44,
                "patient_gender": "Female",
                "insurance_type": "Private",
                "department_name": "General Medicine",
                "ward_name": "GM-Ward-B",
                "bed_id": "GM-B040",
                "admission_date": d_inv.strftime("%Y-%m-%d"),
                "discharge_date": (d_inv - timedelta(days=2)).strftime("%Y-%m-%d"),
                "admission_type": "Emergency",
                "discharge_status": "Discharged",
                "diagnosis_code": "K52.9",
                "diagnosis_name": "Acute Gastroenteritis",
                "icd_category": "Gastrointestinal",
                "severity_tier": "Low",
                "total_charge_usd": 2900.00,
            }
        )

    # 6. Unparseable / Missing Admission Dates & Missing Patient IDs - 8 rows
    bad_dates = ["", "N/A", "2025-13-45", "unknown", "31/02/2025", "2026-01-12"]
    for i, b_dt in enumerate(bad_dates):
        rows.append(
            {
                "admission_id": next_id(),
                "patient_id": "" if i == 0 else f"PAT-9060{i+1}",
                "patient_age": 35,
                "patient_gender": "Male",
                "insurance_type": "Self-Pay",
                "department_name": "Pediatrics & Maternity" if i % 2 else "Cardiology",
                "ward_name": "MAT-Ward" if i % 2 else "CARD-Ward",
                "bed_id": "PEDS-B020" if i % 2 else "CARD-B010",
                "admission_date": b_dt,
                "discharge_date": "2025-07-15",
                "admission_type": "Emergency",
                "discharge_status": "Discharged",
                "diagnosis_code": "I10",
                "diagnosis_name": "Hypertensive Crisis",
                "icd_category": "Cardiovascular",
                "severity_tier": "Moderate",
                "total_charge_usd": 2250.00,
            }
        )

    # 7. Exact Duplicate Admission ID rows - 12 rows
    for i in range(12):
        dup = dict(rows[i * 50])
        rows.append(dup)

    raw_df = pd.DataFrame(rows)
    # Shuffle deterministically so edge cases are distributed across the raw export
    raw_df = raw_df.sample(frac=1.0, random_state=seed).reset_index(drop=True)

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    raw_path = RAW_DIR / "hospital_admissions_raw.csv"
    raw_df.to_csv(raw_path, index=False)

    print(
        f"Generated {len(raw_df):,} raw admission rows ({base_count:,} simulated + "
        f"{len(raw_df) - base_count:,} edge-case rows) -> {raw_path}"
    )
    return raw_df, dept_df, bed_df


if __name__ == "__main__":
    generate_raw_admissions()
