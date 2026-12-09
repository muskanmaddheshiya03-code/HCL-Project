-- =============================================================================
-- Project 14: Hospital Admissions and Bed Occupancy Dashboard
-- File: 04_views_and_kpi_summary.sql
-- Purpose: Production Oracle Reporting Views for Power BI DirectQuery / Import
-- =============================================================================

CREATE OR REPLACE VIEW vw_dept_occupancy_kpi AS
SELECT
    dep.department_id,
    dep.department_name,
    dep.clinical_division,
    dep.licensed_beds,
    dep.target_occupancy_pct,
    COUNT(f.admission_id) AS total_admissions,
    SUM(CASE WHEN f.is_open_stay = 0 THEN 1 ELSE 0 END) AS discharged_stays,
    SUM(f.is_open_stay) AS active_open_inpatients,
    SUM(f.same_day_flag) AS same_day_discharges,
    ROUND(AVG(CASE WHEN f.is_open_stay = 0 THEN f.los_days END), 2) AS alos_discharged_days,
    SUM(f.census_nights_2025) AS occupied_bed_nights,
    dep.licensed_beds * 365 AS available_bed_days,
    ROUND(100 * SUM(f.census_nights_2025) / (dep.licensed_beds * 365), 2) AS occupancy_pct,
    ROUND(SUM(f.total_charge_usd), 2) AS total_charges_usd
FROM dim_department dep
JOIN fact_admissions f ON dep.department_id = f.department_id
GROUP BY dep.department_id, dep.department_name, dep.clinical_division, dep.licensed_beds, dep.target_occupancy_pct;

CREATE OR REPLACE VIEW vw_monthly_occupancy_trend AS
SELECT
    d.year_month,
    d.month_num,
    d.month_name,
    c.department_id,
    dep.department_name,
    SUM(c.admissions_count) AS admissions_count,
    SUM(c.discharges_count) AS discharges_count,
    SUM(c.same_day_cases) AS same_day_cases,
    SUM(c.occupied_beds) AS occupied_bed_nights,
    SUM(c.licensed_beds) AS available_bed_days,
    ROUND(100 * SUM(c.occupied_beds) / SUM(c.licensed_beds), 2) AS occupancy_pct,
    SUM(c.is_peak_load_85) AS peak_load_days_85,
    SUM(c.is_critical_95) AS critical_surge_days_95
FROM fact_daily_bed_census c
JOIN dim_date d ON c.date_key = d.date_key
JOIN dim_department dep ON c.department_id = dep.department_id
GROUP BY d.year_month, d.month_num, d.month_name, c.department_id, dep.department_name;

CREATE OR REPLACE VIEW vw_peak_load_days AS
SELECT
    d.full_date,
    d.year_month,
    d.day_name,
    d.is_weekend,
    SUM(c.occupied_beds) AS total_occupied_beds,
    SUM(c.licensed_beds) AS total_licensed_beds,
    SUM(c.admissions_count) AS total_admissions,
    SUM(c.discharges_count) AS total_discharges,
    ROUND(100 * SUM(c.occupied_beds) / SUM(c.licensed_beds), 2) AS occupancy_pct,
    CASE
        WHEN ROUND(100 * SUM(c.occupied_beds) / SUM(c.licensed_beds), 2) >= 95 THEN 'Critical Surge (>=95%)'
        WHEN ROUND(100 * SUM(c.occupied_beds) / SUM(c.licensed_beds), 2) >= 85 THEN 'High Load (85-94.9%)'
        ELSE 'Normal (<85%)'
    END AS capacity_status
FROM fact_daily_bed_census c
JOIN dim_date d ON c.date_key = d.date_key
GROUP BY d.full_date, d.year_month, d.day_name, d.is_weekend
HAVING ROUND(100 * SUM(c.occupied_beds) / SUM(c.licensed_beds), 2) >= 85;
