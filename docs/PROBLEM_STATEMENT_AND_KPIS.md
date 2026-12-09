# Problem Statement & KPI Definitions: Hospital Admissions and Bed Occupancy Dashboard

## 1. Business Problem Statement

Hospital capacity management directly impacts patient safety, emergency department (ED) boarding times, surgical cancellations, and operational staffing costs. Without unified visibility into **admissions volume**, **average length of stay (ALOS)**, and **daily bed occupancy rates**, hospital administrators face:

- **Chronic Bottlenecks & Surge Days:** Unanticipated occupancy spikes above the 85% safety threshold (and 95% critical surge threshold) cause ED crowding and ambulance diversion.
- **Data Reliability Gaps:** Raw Electronic Health Record (EHR) exports frequently contain inconsistent date formats, same-day discharges (`LOS = 0` days), open inpatient stays missing a discharge date, inverted dates, and overlapping bed or patient stays.
- **Disconnected Reporting:** Clinical teams track manual spreadsheets while Finance and Operations maintain separate SQL queries, leading to conflicting bed-occupancy and ALOS figures.

### Objective
Deliver an auditable, single-source-of-truth **Hospital Admissions & Bed Occupancy Analytics Platform** spanning:
1. **Python ETL & Data Quality Engine** (`pandas` + `datetime` date-handling & overlap detection)
2. **Oracle SQL Star Schema & Analytical Views** (plus executable SQLite parity validation)
3. **Interactive BI Dashboard** (Power BI DAX/M build kit + self-contained interactive Plotly/HTML dashboard with Department, Month, Ward, and Stay Status slicers)

---

## 2. Scope, Calendar Window & Census Conventions

- **Reporting Window:** Full calendar year **2025-01-01 to 2025-12-31** (`365` days).
- **Census Cutoff Date:** `2025-12-31` (exclusive midnight boundary: `2026-01-01`).
- **Hospital Capacity:** **200 licensed inpatient beds** across **6 clinical departments** and **12 wards**:
  - `General Medicine`: 55 beds (`GM-Ward-A`: 30, `GM-Ward-B`: 25)
  - `Cardiology`: 35 beds (`CARD-Ward`: 23, `CCU-StepDown`: 12)
  - `Orthopedics`: 30 beds (`ORTH-Ward-1`: 18, `ORTH-Ward-2`: 12)
  - `Emergency & Trauma`: 30 beds (`ED-Obs-Unit`: 16, `Trauma-Ward`: 14)
  - `Pediatrics & Maternity`: 30 beds (`PEDS-Ward`: 16, `MAT-Ward`: 14)
  - `ICU / Critical Care`: 20 beds (`MICU`: 10, `SICU`: 10)
- **Total Annual Available Bed-Days:** $200 \text{ beds} \times 365 \text{ days} = 73,000 \text{ bed-days}$.

---

## 3. Core KPI Definitions & Formulas

| KPI Name | Definition | Formula / Rule |
|---|---|---|
| **Total Admissions** | Count of valid cleaned admissions starting within the reporting window. | `COUNT(DISTINCT admission_id)` |
| **Discharged Stays** | Stays with a valid `discharge_date <= 2025-12-31` and status `Discharged`. | `COUNT(CASE WHEN is_open_stay = 0 THEN 1 END)` |
| **Active / Open Inpatients** | Patients still admitted at midnight on `2025-12-31` (`discharge_date IS NULL`, status `Admitted`). | `COUNT(CASE WHEN is_open_stay = 1 THEN 1 END)` |
| **Same-Day Discharges** | Admissions discharged on the same calendar day (`admission_date = discharge_date`). | `COUNT(CASE WHEN same_day_flag = 1 THEN 1 END)` |
| **Length of Stay (LOS Days)** | Elapsed calendar days between admission and effective discharge (or census cutoff for open stays). | `effective_discharge_date - admission_date` (`0` for same-day discharge) |
| **ALOS (Discharged Stays)** | Mean LOS across completed discharges (primary clinical benchmark). | `SUM(los_days WHERE is_open_stay = 0) / COUNT(discharged_stays)` |
| **ALOS (All Stays, Censored)** | Mean LOS across all valid stays using `2025-12-31` censoring for active inpatients. | `SUM(los_days) / COUNT(total_admissions)` |
| **Occupied Bed-Nights** | Number of midnight bed-nights occupied within `2025-01-01..2025-12-31`. | Count of `(admission_id, d)` pairs where `d >= admission_date` and `d < census_end_exclusive` |
| **Available Bed-Days** | Licensed bed capacity across the selected period. | `SUM(licensed_beds * days_in_period)` |
| **Bed Occupancy Rate (%)** | Midnight census utilization rate. | `(Occupied Bed-Nights / Available Bed-Days) * 100` |
| **Peak-Load Days (>=85%)** | Days where hospital-wide occupancy reaches or exceeds the **85% safe operating threshold**. | `COUNT(d WHERE daily_occupancy_pct >= 85.0)` |
| **Critical Surge Days (>=95%)** | Days where hospital-wide occupancy reaches or exceeds **95% capacity**. | `COUNT(d WHERE daily_occupancy_pct >= 95.0)` |
| **Bed Turnover Rate** | Average discharges per licensed bed over the reporting period. | `Discharged Stays / Licensed Beds` |

### Midnight Census Convention vs. Same-Day Discharges
Following standard inpatient hospital reporting:
- A stay contributes a midnight bed-night on date `d` if and only if `admission_date <= d < census_end_exclusive`, where:
  - For discharged stays: `census_end_exclusive = discharge_date`.
  - For active/open stays still in-house on `2025-12-31`: `census_end_exclusive = 2026-01-01` (meaning the patient occupies a bed at midnight on `2025-12-31`).
- **Same-day discharges** (`admission_date == discharge_date`) have `los_days = 0`, `census_nights = 0`, and `same_day_flag = 1`. They are explicitly counted in **Total Admissions**, **Same-Day Discharges**, and **Same-Day Rate (%)** so emergency/day-case volume is never lost while preventing artificial inflation of midnight bed-night occupancy.

---

## 4. Edge-Case & Data Quality Business Rules

| Edge Case | Detection Rule | Resolution Action |
|---|---|---|
| **Mixed Date Formats** | Parse against ISO `%Y-%m-%d`, `%d/%m/%Y`, `%m-%d-%Y`, `%Y/%m/%d %H:%M:%S`. | Normalize all dates to ISO `YYYY-MM-DD`; quarantine unparseable rows. |
| **Same-Day Discharge** | `discharge_date == admission_date` | Retain as valid stay with `los_days = 0`, `same_day_flag = 1`. |
| **Valid Open / Active Stay** | `discharge_date IS NULL` AND `discharge_status = 'Admitted'` AND `admission_date >= '2025-11-15'` | Retain as active inpatient (`is_open_stay = 1`), censor LOS to `2025-12-31`, set `census_end_exclusive = 2026-01-01`. |
| **Anomalous Missing Discharge** | `discharge_date IS NULL` AND (`discharge_status != 'Admitted'` OR `admission_date < '2025-11-15'`) | Flag as stale/missing discharge anomaly and quarantine in `quarantined_raw_rows.csv` so occupancy is not artificially pinned at 100%. |
| **Inverted Dates (Negative LOS)** | `discharge_date < admission_date` | Quarantine (`QUAR_NEGATIVE_LOS`). |
| **Duplicate Admission ID** | Repeated `admission_id` | Keep canonical first record; quarantine duplicates (`QUAR_DUPLICATE_ID`). |
| **Overlapping Patient Stays** | Same `patient_id` with overlapping `[admission_date, census_end_exclusive)` intervals | Deduplicate exact/erroneous overlapping duplicates (`QUAR_PATIENT_OVERLAP`) or flag concurrent inter-department transfers (`overlap_patient_flag = 1`) and log in `overlapping_stays_audit.csv`. |
| **Overlapping Bed Stays** | Same `bed_id` assigned to two distinct admissions on overlapping dates | Flag (`overlap_bed_flag = 1`) and log in `overlapping_stays_audit.csv` for bed-board audit. |
