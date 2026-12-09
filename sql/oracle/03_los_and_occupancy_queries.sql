-- =============================================================================
-- Project 14: Hospital Admissions and Bed Occupancy Dashboard
-- File: 03_los_and_occupancy_queries.sql
-- Purpose: Core Oracle SQL analytical queries for LOS, Occupancy, Peak-Load & Overlaps
-- =============================================================================

-- Q1. Hospital-Wide Executive KPIs (Admissions, ALOS, Occupancy %)
SELECT
    COUNT(*) AS total_admissions,
    SUM(CASE WHEN is_open_stay = 0 THEN 1 ELSE 0 END) AS discharged_stays,
    SUM(is_open_stay) AS active_open_inpatients,
    SUM(same_day_flag) AS same_day_discharges,
    ROUND(100 * SUM(same_day_flag) / COUNT(*), 2) AS same_day_rate_pct,
    ROUND(AVG(CASE WHEN is_open_stay = 0 THEN los_days END), 2) AS alos_discharged_days,
    ROUND(AVG(los_days), 2) AS alos_all_stays_censored_days,
    SUM(census_nights_2025) AS total_occupied_bed_nights
FROM fact_admissions;

-- Q2. Department-Level ALOS, Bed Turnover, and Annual Occupancy %
SELECT
    dep.department_id,
    dep.department_name,
    dep.licensed_beds,
    COUNT(f.admission_id) AS total_admissions,
    SUM(f.same_day_flag) AS same_day_discharges,
    SUM(f.is_open_stay) AS active_inpatients,
    ROUND(AVG(CASE WHEN f.is_open_stay = 0 THEN f.los_days END), 2) AS alos_discharged,
    ROUND(MEDIAN(CASE WHEN f.is_open_stay = 0 THEN f.los_days END), 2) AS median_los_discharged,
    SUM(f.census_nights_2025) AS occupied_bed_nights,
    dep.licensed_beds * 365 AS available_bed_days,
    ROUND(100 * SUM(f.census_nights_2025) / (dep.licensed_beds * 365), 2) AS occupancy_pct,
    ROUND(SUM(CASE WHEN f.is_open_stay = 0 THEN 1 ELSE 0 END) / dep.licensed_beds, 2) AS bed_turnover_rate,
    RANK() OVER (ORDER BY SUM(f.census_nights_2025) / (dep.licensed_beds * 365) DESC) AS utilization_rank
FROM dim_department dep
JOIN fact_admissions f ON dep.department_id = f.department_id
GROUP BY dep.department_id, dep.department_name, dep.licensed_beds
ORDER BY occupancy_pct DESC;

-- Q3. Monthly Occupancy Rate (%) and Admissions Trend
SELECT
    d.year_month,
    d.month_num,
    d.month_name,
    SUM(c.admissions_count) AS monthly_admissions,
    SUM(c.discharges_count) AS monthly_discharges,
    SUM(c.same_day_cases) AS monthly_same_day_cases,
    SUM(c.occupied_beds) AS occupied_bed_nights,
    SUM(c.licensed_beds) AS available_bed_days,
    ROUND(100 * SUM(c.occupied_beds) / SUM(c.licensed_beds), 2) AS monthly_occupancy_pct,
    SUM(CASE WHEN c.occupancy_pct >= 85 THEN 1 ELSE 0 END) AS dept_peak_load_days
FROM fact_daily_bed_census c
JOIN dim_date d ON c.date_key = d.date_key
GROUP BY d.year_month, d.month_num, d.month_name
ORDER BY d.month_num;

-- Q4. Top 15 Hospital-Wide Peak-Load Days (>=85% Occupancy) with RANK()
WITH daily_hospital AS (
    SELECT
        d.full_date,
        d.day_name,
        SUM(c.occupied_beds) AS total_occupied_beds,
        SUM(c.licensed_beds) AS total_licensed_beds,
        SUM(c.admissions_count) AS total_admissions,
        SUM(c.discharges_count) AS total_discharges,
        ROUND(100 * SUM(c.occupied_beds) / SUM(c.licensed_beds), 2) AS occupancy_pct
    FROM fact_daily_bed_census c
    JOIN dim_date d ON c.date_key = d.date_key
    GROUP BY d.full_date, d.day_name
)
SELECT
    full_date,
    day_name,
    total_occupied_beds,
    total_licensed_beds,
    total_admissions,
    total_discharges,
    occupancy_pct,
    RANK() OVER (ORDER BY occupancy_pct DESC, total_occupied_beds DESC) AS peak_rank
FROM daily_hospital
WHERE occupancy_pct >= 85.0
ORDER BY peak_rank, full_date
FETCH FIRST 15 ROWS ONLY;

-- Q5. Window-Function Overlapping Stay Audit (Patient & Bed Conflicts)
SELECT
    'PATIENT_OVERLAP' AS conflict_type,
    a.patient_id AS entity_id,
    a.admission_id AS stay_1,
    b.admission_id AS stay_2,
    a.department_id AS dept_1,
    b.department_id AS dept_2,
    a.admission_date AS start_1,
    a.effective_discharge_date AS end_1,
    b.admission_date AS start_2,
    b.effective_discharge_date AS end_2
FROM fact_admissions a
JOIN fact_admissions b
  ON a.patient_id = b.patient_id
 AND a.admission_id < b.admission_id
 AND a.admission_date < b.census_end_exclusive
 AND b.admission_date < a.census_end_exclusive
UNION ALL
SELECT
    'BED_DOUBLE_BOOKED' AS conflict_type,
    a.bed_id AS entity_id,
    a.admission_id AS stay_1,
    b.admission_id AS stay_2,
    a.department_id AS dept_1,
    b.department_id AS dept_2,
    a.admission_date AS start_1,
    a.effective_discharge_date AS end_1,
    b.admission_date AS start_2,
    b.effective_discharge_date AS end_2
FROM fact_admissions a
JOIN fact_admissions b
  ON a.bed_id = b.bed_id
 AND a.admission_id < b.admission_id
 AND a.census_nights_2025 > 0
 AND b.census_nights_2025 > 0
 AND a.admission_date < b.census_end_exclusive
 AND b.admission_date < a.census_end_exclusive
ORDER BY conflict_type, entity_id, start_1;
