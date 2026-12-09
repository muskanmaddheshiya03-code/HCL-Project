# Data Quality & Reconciliation Report

## 1. Raw-to-Clean Row Funnel

| Stage | Row Count | Notes |
|---|---:|---|
| Raw CSV Rows (`hospital_admissions_raw.csv`) | 15,032 | Includes simulated EHR mixed formats & seeded edge cases |
| Quarantined Rows (`quarantined_raw_rows.csv`) | 38 | Excluded from `fact_admissions` with explicit audit tags |
| **Validated Clean Admissions (`fact_admissions`)** | **14,994** | **100% reconciled across Python & SQLite** |

## 2. Quarantine Breakdown by Rule

| Quarantine Reason | Rows Removed |
|---|---:|
| `QUAR_DUPLICATE_ADMISSION_ID` | 12 |
| `QUAR_NEGATIVE_LOS` | 9 |
| `QUAR_STALE_MISSING_DISCHARGE_DATE` | 8 |
| `QUAR_INVALID_CORE_OR_ADMISSION_DATE` | 5 |
| `QUAR_PATIENT_SAME_DEPT_OVERLAP` | 3 |
| `QUAR_OUT_OF_REPORTING_WINDOW` | 1 |

## 3. Core Edge-Case Test Handling

- **Same-Day Discharges (`los_days = 0`, `same_day_flag = 1`):** **2,206** stays retained with `LOS = 0 days`, tracked in both `fact_admissions` and `fact_daily_bed_census.same_day_cases`.
- **Active / Open Inpatients (`is_open_stay = 1`):** **175** valid late-year inpatients still admitted at `2025-12-31` (`discharge_date IS NULL`, `discharge_status = 'Admitted'`) censored at `2025-12-31` (`census_end_exclusive = 2026-01-01`).
- **Stale Missing Discharge Dates:** **8** anomalous rows from earlier months missing `discharge_date` were quarantined so they do not artificially pin bed occupancy.
- **Overlapping Stays Audited (`overlapping_stays_audit.csv`):**
  - Same-department duplicate patient overlaps quarantined: **3**
  - Cross-department transfer/concurrent patient overlaps retained & flagged (`overlap_patient_flag = 1`): **6** admissions
  - Double-booked physical bed overlaps retained & flagged (`overlap_bed_flag = 1`): **25** admissions

## 4. Python vs. SQL Reconciliation

| Metric | Python (`pandas`) | SQLite Star Schema | Interval SQL Join | Diff |
|---|---:|---:|---:|---:|
| Clean Admissions | 14,994 | 14,994 | — | `0` |
| Discharged Stays | 14,819 | 14,819 | — | `0` |
| Active Open Stays | 175 | 175 | — | `0` |
| Same-Day Discharges | 2,206 | 2,206 | — | `0` |
| ALOS (Discharged, Days) | 3.6517 | 3.6517 | — | `0.0000` |
| Occupied Bed-Nights (2025) | 54,863 | 54,863 | 54,863 | `0` |
