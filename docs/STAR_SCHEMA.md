# Star Schema & Data Architecture

## 1. Dimensional Model Overview

The warehouse follows a **Kimball Star Schema** centered on two complementary fact tables:
1. **`fact_admissions`** (grain: one row per validated inpatient admission) — powers ALOS, same-day discharge rates, admission source breakdown, diagnosis mix, and overlap/quality flags.
2. **`fact_daily_bed_census`** (grain: one row per `(calendar_date, department_id)` aggregated from expanded daily stay intervals, or `(calendar_date, bed_id)`) — powers exact Bed Occupancy %, Peak-Load Days (`>=85%`, `>=95%`), and monthly capacity utilization in SQL and Power BI without expensive many-to-many interval joins at report render time.

---

## 2. Entity-Relationship (Star Schema) Diagram

```mermaid
erDiagram
    DIM_DATE ||--o{ FACT_ADMISSIONS : "admission_date_key"
    DIM_DATE ||--o{ FACT_DAILY_BED_CENSUS : "date_key"
    DIM_DEPARTMENT ||--o{ FACT_ADMISSIONS : "department_id"
    DIM_DEPARTMENT ||--o{ DIM_WARD_BED : "department_id"
    DIM_DEPARTMENT ||--o{ FACT_DAILY_BED_CENSUS : "department_id"
    DIM_WARD_BED ||--o{ FACT_ADMISSIONS : "bed_id"
    DIM_PATIENT ||--o{ FACT_ADMISSIONS : "patient_id"
    DIM_DIAGNOSIS ||--o{ FACT_ADMISSIONS : "diagnosis_code"

    DIM_DATE {
        int date_key PK
        date full_date
        int year_num
        int quarter_num
        int month_num
        varchar month_name
        varchar year_month
        int week_of_year
        varchar day_name
        int is_weekend
    }

    DIM_DEPARTMENT {
        varchar department_id PK
        varchar department_name
        int licensed_beds
        number target_occupancy_pct
        varchar clinical_division
    }

    DIM_WARD_BED {
        varchar bed_id PK
        varchar ward_name
        varchar department_id FK
        varchar bed_type
        varchar wing
    }

    DIM_PATIENT {
        varchar patient_id PK
        int age
        varchar age_group
        varchar gender
        varchar insurance_type
    }

    DIM_DIAGNOSIS {
        varchar diagnosis_code PK
        varchar diagnosis_name
        varchar icd_category
        varchar severity_tier
    }

    FACT_ADMISSIONS {
        varchar admission_id PK
        varchar patient_id FK
        varchar department_id FK
        varchar bed_id FK
        varchar diagnosis_code FK
        int admission_date_key FK
        int discharge_date_key
        date admission_date
        date discharge_date
        date effective_discharge_date
        varchar admission_type
        varchar discharge_status
        int los_days
        int census_nights_2025
        int same_day_flag
        int is_open_stay
        int overlap_patient_flag
        int overlap_bed_flag
        number total_charge_usd
    }

    FACT_DAILY_BED_CENSUS {
        int date_key FK
        varchar department_id FK
        date full_date
        int licensed_beds
        int occupied_beds
        int same_day_cases
        int admissions_count
        int discharges_count
        number occupancy_pct
        int is_peak_load_85
        int is_critical_95
    }
```

---

## 3. Table Specifications

| Table | Type | Grain | Primary Key | Notes |
|---|---|---|---|---|
| `dim_date` | Dimension | 1 row per day (`2025-01-01`..`2025-12-31`) | `date_key` (`YYYYMMDD`) | Supports Month, Quarter, Weekday/Weekend, and Peak-Load slicing. |
| `dim_department` | Dimension | 1 row per clinical department (6 rows) | `department_id` | Stores authoritative `licensed_beds` capacity (`200` total). |
| `dim_ward_bed` | Dimension | 1 row per physical bed (`200` rows) | `bed_id` | Links wards (`12` wards) & bed types (`ICU`, `Telemetry`, `General`, `Pediatric`, `Surgical`, `Observation`). |
| `dim_patient` | Dimension | 1 row per unique patient | `patient_id` | Demographics (`age_group`, `gender`, `insurance_type`). |
| `dim_diagnosis` | Dimension | 1 row per primary ICD-10 group | `diagnosis_code` | Severity tiers (`Low`, `Moderate`, `High`, `Critical`). |
| `fact_admissions` | Fact | 1 row per validated admission | `admission_id` | Pre-computes `los_days`, `census_nights_2025`, `same_day_flag`, `is_open_stay`, and overlap audit flags. |
| `fact_daily_bed_census` | Fact | 1 row per `(date_key, department_id)` (`2,190` rows) | `(date_key, department_id)` | Daily midnight census expansion reconciled 100% with `fact_admissions`. |
