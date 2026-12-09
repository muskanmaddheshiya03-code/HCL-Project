"""Independent 20-Patient Scalar LOS & Occupancy Verification Script.

Selects 20 representative admissions (including normal stays, same-day
discharges, active open stays, cross-department patient overlaps, and
double-booked bed overlaps), recomputes LOS and census nights purely from
raw CSV strings using Python standard-library `csv` + `datetime` (without
pandas), and reconciles 20/20 against both `fact_admissions.csv` and SQLite SQL.
"""

from __future__ import annotations

import csv
import sqlite3
from datetime import date, datetime
from pathlib import Path
from typing import Dict, List, Optional


BASE_DIR = Path(__file__).resolve().parents[1]
RAW_PATH = BASE_DIR / "data" / "raw" / "hospital_admissions_raw.csv"
FACT_PATH = BASE_DIR / "data" / "processed" / "fact_admissions.csv"
DB_PATH = BASE_DIR / "data" / "processed" / "hospital_occupancy.db"
REPORTS_DIR = BASE_DIR / "reports"

CENSUS_CUTOFF = date(2025, 12, 31)
CENSUS_END_EXCL = date(2026, 1, 1)
DATE_FORMATS = (
    "%Y-%m-%d",
    "%Y/%m/%d %H:%M:%S",
    "%Y-%m-%d %H:%M:%S",
    "%d/%m/%Y",
    "%m-%d-%Y",
    "%Y/%m/%d",
)


def scalar_parse_date(text: str) -> Optional[date]:
    cleaned = (text or "").strip()
    if not cleaned:
        return None
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(cleaned, fmt).date()
        except ValueError:
            continue
    return None


def verify_20_patients() -> List[Dict[str, object]]:
    with open(FACT_PATH, newline="", encoding="utf-8") as fh:
        fact_rows = list(csv.DictReader(fh))
    fact_by_id = {r["admission_id"]: r for r in fact_rows}

    with open(RAW_PATH, newline="", encoding="utf-8") as fh:
        raw_by_id: Dict[str, Dict[str, str]] = {}
        for r in csv.DictReader(fh):
            aid = r["admission_id"].strip()
            if aid not in raw_by_id:
                raw_by_id[aid] = r

    # Pick stratified 20 sample admissions covering every key test case
    same_day = [r["admission_id"] for r in fact_rows if r["same_day_flag"] == "1"][:4]
    open_stays = [r["admission_id"] for r in fact_rows if r["is_open_stay"] == "1"][:4]
    pat_ov = [r["admission_id"] for r in fact_rows if r["overlap_patient_flag"] == "1"][:3]
    bed_ov = [r["admission_id"] for r in fact_rows if r["overlap_bed_flag"] == "1"][:3]
    long_stays = sorted(
        [r for r in fact_rows if r["is_open_stay"] == "0" and int(r["los_days"]) >= 10],
        key=lambda x: (-int(x["los_days"]), x["admission_id"]),
    )
    long_ids = [r["admission_id"] for r in long_stays[:3]]
    standard = [
        r["admission_id"]
        for r in fact_rows
        if r["same_day_flag"] == "0"
        and r["is_open_stay"] == "0"
        and r["overlap_patient_flag"] == "0"
        and r["overlap_bed_flag"] == "0"
        and 1 <= int(r["los_days"]) <= 6
    ][:3]

    selected_ids = same_day + open_stays + pat_ov + bed_ov + long_ids + standard
    # Ensure exact 20 unique admission_ids
    seen = set()
    unique_ids: List[str] = []
    for aid in selected_ids:
        if aid not in seen:
            seen.add(aid)
            unique_ids.append(aid)
    for r in fact_rows:
        if len(unique_ids) >= 20:
            break
        if r["admission_id"] not in seen:
            seen.add(r["admission_id"])
            unique_ids.append(r["admission_id"])
    unique_ids = unique_ids[:20]

    # Query SQLite independently using julianday arithmetic
    conn = sqlite3.connect(DB_PATH)
    try:
        placeholders = ",".join("?" for _ in unique_ids)
        sql_rows = conn.execute(
            f"""
            SELECT
                admission_id,
                CAST(julianday(effective_discharge_date) - julianday(admission_date) AS INTEGER) AS sql_los_days,
                CAST(julianday(census_end_exclusive) - julianday(admission_date) AS INTEGER) AS sql_census_nights,
                same_day_flag,
                is_open_stay
            FROM fact_admissions
            WHERE admission_id IN ({placeholders})
            """,
            unique_ids,
        ).fetchall()
    finally:
        conn.close()
    sql_by_id = {row[0]: row for row in sql_rows}

    results: List[Dict[str, object]] = []
    for aid in unique_ids:
        raw_r = raw_by_id[aid]
        fact_r = fact_by_id[aid]
        sql_r = sql_by_id[aid]

        adm_dt = scalar_parse_date(raw_r["admission_date"])
        disc_dt = scalar_parse_date(raw_r["discharge_date"])
        assert adm_dt is not None, f"Unparseable admission_date for {aid}"

        is_open = 1 if disc_dt is None else 0
        eff_disc = min(disc_dt, CENSUS_CUTOFF) if disc_dt is not None else CENSUS_CUTOFF
        census_excl = CENSUS_END_EXCL if is_open == 1 else min(disc_dt, CENSUS_END_EXCL)

        manual_los = (eff_disc - adm_dt).days
        manual_same_day = 1 if (is_open == 0 and disc_dt == adm_dt) else 0
        manual_census_nights = max(0, (census_excl - adm_dt).days)

        fact_los = int(fact_r["los_days"])
        fact_nights = int(fact_r["census_nights_2025"])
        sql_los = int(sql_r[1])
        sql_nights = int(sql_r[2])

        match_all = (
            manual_los == fact_los == sql_los
            and manual_census_nights == fact_nights == sql_nights
            and manual_same_day == int(fact_r["same_day_flag"]) == int(sql_r[3])
            and is_open == int(fact_r["is_open_stay"]) == int(sql_r[4])
        )
        assert match_all, f"Mismatch on {aid}: manual=({manual_los},{manual_census_nights}), fact=({fact_los},{fact_nights}), sql=({sql_los},{sql_nights})"

        case_type = (
            "Same-Day Discharge"
            if manual_same_day == 1
            else (
                "Active Open Stay"
                if is_open == 1
                else (
                    "Patient Overlap (Transfer)"
                    if fact_r["overlap_patient_flag"] == "1"
                    else (
                        "Bed Overlap (Audit)"
                        if fact_r["overlap_bed_flag"] == "1"
                        else ("Long Stay (>=10d)" if manual_los >= 10 else "Standard Stay")
                    )
                )
            )
        )

        results.append(
            {
                "admission_id": aid,
                "patient_id": raw_r["patient_id"],
                "department_raw": raw_r["department_name"].strip(),
                "test_case_type": case_type,
                "raw_admission_date": raw_r["admission_date"],
                "raw_discharge_date": raw_r["discharge_date"] or "<NULL - Admitted>",
                "iso_admission_date": adm_dt.isoformat(),
                "iso_effective_discharge": eff_disc.isoformat(),
                "manual_los_days": manual_los,
                "fact_los_days": fact_los,
                "sql_los_days": sql_los,
                "manual_census_nights": manual_census_nights,
                "same_day_flag": manual_same_day,
                "is_open_stay": is_open,
                "status": "MATCH",
            }
        )

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    csv_out = REPORTS_DIR / "verification_20_patients.csv"
    with open(csv_out, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)

    md_rows = "\n".join(
        f"| {r['admission_id']} | {r['patient_id']} | {r['test_case_type']} | "
        f"`{r['raw_admission_date']}` -> `{r['raw_discharge_date']}` | "
        f"{r['manual_los_days']} | {r['fact_los_days']} | {r['sql_los_days']} | "
        f"{r['manual_census_nights']} | **{r['status']}** |"
        for r in results
    )
    md_text = f"""# 20-Patient Manual Length-of-Stay (LOS) Verification Report

This audit independently recomputes Length of Stay (`los_days`), Same-Day Discharge flags, Open-Stay censoring (`2025-12-31`), and 2025 Midnight Census Nights for **20 stratified sample admissions** directly from raw CSV date strings using pure Python `datetime` scalar logic (zero `pandas` dependency), and reconciles against both `fact_admissions.csv` and SQLite `julianday()` SQL arithmetic.

**Result:** **20 / 20 admissions matched (100.0% parity across Raw Scalar Python, Processed Fact Table, and SQLite SQL).**

| Admission ID | Patient ID | Test Case | Raw Dates (Adm -> Disc) | Manual LOS | Fact LOS | SQL LOS | 2025 Census Nights | Verification |
|---|---|---|---|---:|---:|---:|---:|---|
{md_rows}
"""
    (REPORTS_DIR / "verification_20_patients.md").write_text(md_text, encoding="utf-8")
    print(f"Verified 20 / 20 sample patients successfully -> {REPORTS_DIR / 'verification_20_patients.md'}")
    return results


if __name__ == "__main__":
    verify_20_patients()
