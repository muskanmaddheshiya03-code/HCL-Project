-- =============================================================================
-- Project 14: Hospital Admissions and Bed Occupancy Dashboard
-- File: sql/sqlite/hospital_occupancy_queries.sql
-- Purpose: Directly executable SQLite query suite matching Oracle analytics
-- Run: sqlite3 data/processed/hospital_occupancy.db < sql/sqlite/hospital_occupancy_queries.sql
-- =============================================================================

.headers on
.mode column

-- 1. Executive Hospital KPIs
SELECT
    COUNT(*) AS total_admissions,
    SUM(CASE WHEN is_open_stay = 0 THEN 1 ELSE 0 END) AS discharged_stays,
    SUM(is_open_stay) AS open_stays,
    SUM(same_day_flag) AS same_day_discharges,
    ROUND(AVG(CASE WHEN is_open_stay = 0 THEN los_days * 1.0 END), 2) AS alos_discharged,
    SUM(census_nights_2025) AS occupied_bed_nights
FROM fact_admissions;

-- 2. Department Occupancy & ALOS Summary
SELECT
    dep.department_name,
    dep.licensed_beds,
    COUNT(f.admission_id) AS admissions,
    SUM(f.same_day_flag) AS same_day,
    ROUND(AVG(CASE WHEN f.is_open_stay = 0 THEN f.los_days * 1.0 END), 2) AS alos_discharged,
    ROUND(100.0 * SUM(f.census_nights_2025) / (dep.licensed_beds * 365.0), 2) AS occupancy_pct
FROM dim_department dep
JOIN fact_admissions f ON dep.department_id = f.department_id
GROUP BY dep.department_id, dep.department_name, dep.licensed_beds
ORDER BY occupancy_pct DESC;

-- 3. Monthly Admissions & Bed Occupancy Trend
SELECT
    d.year_month,
    d.month_name,
    SUM(c.admissions_count) AS admissions,
    SUM(c.discharges_count) AS discharges,
    SUM(c.same_day_cases) AS same_day_cases,
    ROUND(100.0 * SUM(c.occupied_beds) / SUM(c.licensed_beds), 2) AS occupancy_pct
FROM fact_daily_bed_census c
JOIN dim_date d ON c.date_key = d.date_key
GROUP BY d.year_month, d.month_num, d.month_name
ORDER BY d.month_num;

-- 4. Top 10 Peak-Load Days (>=85% Occupancy)
SELECT
    full_date,
    day_name,
    total_occupied_beds,
    total_licensed_beds,
    occupancy_pct
FROM vw_hospital_daily_occupancy
WHERE occupancy_pct >= 85.0
ORDER BY occupancy_pct DESC, full_date ASC
LIMIT 10;
