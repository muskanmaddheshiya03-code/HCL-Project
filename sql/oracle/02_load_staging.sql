-- =============================================================================
-- Project 14: Hospital Admissions and Bed Occupancy Dashboard
-- File: 02_load_staging.sql
-- Purpose: Oracle SQL date normalization, cleansing, deduplication & star load
-- =============================================================================

-- Step 1: Populate 365-day calendar dimension for 2025
INSERT INTO dim_date (
    date_key, full_date, year_num, quarter_num, month_num,
    month_name, year_month, week_of_year, day_of_month, day_name, is_weekend
)
SELECT
    TO_NUMBER(TO_CHAR(d, 'YYYYMMDD')) AS date_key,
    d AS full_date,
    EXTRACT(YEAR FROM d) AS year_num,
    TO_NUMBER(TO_CHAR(d, 'Q')) AS quarter_num,
    EXTRACT(MONTH FROM d) AS month_num,
    TO_CHAR(d, 'Mon', 'NLS_DATE_LANGUAGE=ENGLISH') AS month_name,
    TO_CHAR(d, 'YYYY-MM') AS year_month,
    TO_NUMBER(TO_CHAR(d, 'IW')) AS week_of_year,
    EXTRACT(DAY FROM d) AS day_of_month,
    TO_CHAR(d, 'Dy', 'NLS_DATE_LANGUAGE=ENGLISH') AS day_name,
    CASE WHEN TO_CHAR(d, 'DY', 'NLS_DATE_LANGUAGE=ENGLISH') IN ('SAT', 'SUN') THEN 1 ELSE 0 END AS is_weekend
FROM (
    SELECT DATE '2025-01-01' + LEVEL - 1 AS d
    FROM dual
    CONNECT BY LEVEL <= 365
);

-- Step 2: Clean & Load fact_admissions from staging with mixed-format parsing
INSERT INTO fact_admissions (
    admission_id, patient_id, department_id, bed_id, diagnosis_code,
    admission_date_key, discharge_date_key, admission_date, discharge_date,
    effective_discharge_date, census_end_exclusive, admission_type,
    discharge_status, los_days, census_nights_2025, same_day_flag,
    is_open_stay, overlap_patient_flag, overlap_bed_flag, total_charge_usd
)
WITH parsed_stg AS (
    SELECT
        TRIM(s.admission_id) AS admission_id,
        TRIM(s.patient_id) AS patient_id,
        d.department_id,
        TRIM(s.bed_id) AS bed_id,
        TRIM(s.diagnosis_code) AS diagnosis_code,
        COALESCE(
            TO_DATE(TRIM(s.admission_date_raw) DEFAULT NULL ON CONVERSION ERROR, 'YYYY-MM-DD'),
            TO_DATE(TRIM(s.admission_date_raw) DEFAULT NULL ON CONVERSION ERROR, 'YYYY/MM/DD HH24:MI:SS'),
            TO_DATE(TRIM(s.admission_date_raw) DEFAULT NULL ON CONVERSION ERROR, 'DD/MM/YYYY'),
            TO_DATE(TRIM(s.admission_date_raw) DEFAULT NULL ON CONVERSION ERROR, 'MM-DD-YYYY')
        ) AS adm_dt,
        COALESCE(
            TO_DATE(TRIM(s.discharge_date_raw) DEFAULT NULL ON CONVERSION ERROR, 'YYYY-MM-DD'),
            TO_DATE(TRIM(s.discharge_date_raw) DEFAULT NULL ON CONVERSION ERROR, 'YYYY/MM/DD HH24:MI:SS'),
            TO_DATE(TRIM(s.discharge_date_raw) DEFAULT NULL ON CONVERSION ERROR, 'DD/MM/YYYY'),
            TO_DATE(TRIM(s.discharge_date_raw) DEFAULT NULL ON CONVERSION ERROR, 'MM-DD-YYYY')
        ) AS disc_dt,
        TRIM(s.admission_type) AS admission_type,
        TRIM(s.discharge_status) AS discharge_status,
        s.total_charge_usd,
        ROW_NUMBER() OVER (PARTITION BY TRIM(s.admission_id) ORDER BY ROWID) AS dup_rn
    FROM stg_hospital_admissions s
    JOIN dim_department d
      ON UPPER(REGEXP_REPLACE(TRIM(s.department_name), '\s+', ' ')) = UPPER(d.department_name)
    WHERE TRIM(s.patient_id) IS NOT NULL
),
validated_stg AS (
    SELECT
        p.*,
        CASE WHEN p.disc_dt IS NULL THEN 1 ELSE 0 END AS is_open_stay,
        LEAST(NVL(p.disc_dt, DATE '2025-12-31'), DATE '2025-12-31') AS effective_discharge_date,
        CASE
            WHEN p.disc_dt IS NULL THEN DATE '2026-01-01'
            ELSE LEAST(p.disc_dt, DATE '2026-01-01')
        END AS census_end_exclusive
    FROM parsed_stg p
    WHERE p.dup_rn = 1
      AND p.adm_dt BETWEEN DATE '2025-01-01' AND DATE '2025-12-31'
      -- Quarantine negative LOS and stale missing discharge dates
      AND (p.disc_dt IS NULL OR p.disc_dt >= p.adm_dt)
      AND NOT (p.disc_dt IS NULL AND (p.discharge_status <> 'Admitted' OR p.adm_dt < DATE '2025-11-15'))
),
overlap_flagged AS (
    SELECT
        v.*,
        -- Same-department patient overlap deduplication
        LAG(v.census_end_exclusive) OVER (
            PARTITION BY v.patient_id, v.department_id
            ORDER BY v.adm_dt, v.effective_discharge_date, v.admission_id
        ) AS prev_same_dept_end,
        -- Cross-department patient overlap audit flag
        CASE
            WHEN v.adm_dt < LAG(v.census_end_exclusive) OVER (PARTITION BY v.patient_id ORDER BY v.adm_dt, v.admission_id)
              OR v.census_end_exclusive > LEAD(v.adm_dt) OVER (PARTITION BY v.patient_id ORDER BY v.adm_dt, v.admission_id)
            THEN 1 ELSE 0
        END AS overlap_patient_flag,
        -- Bed double-booking audit flag
        CASE
            WHEN v.adm_dt < LAG(v.census_end_exclusive) OVER (PARTITION BY v.bed_id ORDER BY v.adm_dt, v.admission_id)
              OR v.census_end_exclusive > LEAD(v.adm_dt) OVER (PARTITION BY v.bed_id ORDER BY v.adm_dt, v.admission_id)
            THEN 1 ELSE 0
        END AS overlap_bed_flag
    FROM validated_stg v
)
SELECT
    admission_id,
    patient_id,
    department_id,
    bed_id,
    diagnosis_code,
    TO_NUMBER(TO_CHAR(adm_dt, 'YYYYMMDD')) AS admission_date_key,
    CASE WHEN disc_dt IS NOT NULL THEN TO_NUMBER(TO_CHAR(disc_dt, 'YYYYMMDD')) END AS discharge_date_key,
    adm_dt AS admission_date,
    disc_dt AS discharge_date,
    effective_discharge_date,
    census_end_exclusive,
    admission_type,
    discharge_status,
    TRUNC(effective_discharge_date - adm_dt) AS los_days,
    GREATEST(0, TRUNC(census_end_exclusive - adm_dt)) AS census_nights_2025,
    CASE WHEN is_open_stay = 0 AND disc_dt = adm_dt THEN 1 ELSE 0 END AS same_day_flag,
    is_open_stay,
    overlap_patient_flag,
    overlap_bed_flag,
    total_charge_usd
FROM overlap_flagged
WHERE prev_same_dept_end IS NULL OR adm_dt >= prev_same_dept_end;

-- Step 3: Populate fact_daily_bed_census via calendar range expansion
INSERT INTO fact_daily_bed_census (
    date_key, department_id, full_date, licensed_beds, occupied_beds,
    same_day_cases, admissions_count, discharges_count,
    occupancy_pct, is_peak_load_85, is_critical_95
)
WITH grid AS (
    SELECT d.date_key, d.full_date, dep.department_id, dep.licensed_beds
    FROM dim_date d
    CROSS JOIN dim_department dep
),
daily_occ AS (
    SELECT
        g.date_key,
        g.department_id,
        g.full_date,
        g.licensed_beds,
        COUNT(CASE WHEN f.admission_date <= g.full_date AND g.full_date < f.census_end_exclusive THEN 1 END) AS occupied_beds,
        COUNT(CASE WHEN f.same_day_flag = 1 AND f.admission_date = g.full_date THEN 1 END) AS same_day_cases,
        COUNT(CASE WHEN f.admission_date = g.full_date THEN 1 END) AS admissions_count,
        COUNT(CASE WHEN f.is_open_stay = 0 AND f.discharge_date = g.full_date THEN 1 END) AS discharges_count
    FROM grid g
    LEFT JOIN fact_admissions f
      ON f.department_id = g.department_id
     AND (
          (f.admission_date <= g.full_date AND g.full_date < f.census_end_exclusive)
          OR f.admission_date = g.full_date
          OR f.discharge_date = g.full_date
     )
    GROUP BY g.date_key, g.department_id, g.full_date, g.licensed_beds
)
SELECT
    date_key,
    department_id,
    full_date,
    licensed_beds,
    occupied_beds,
    same_day_cases,
    admissions_count,
    discharges_count,
    ROUND(100 * occupied_beds / licensed_beds, 2) AS occupancy_pct,
    CASE WHEN (100 * occupied_beds / licensed_beds) >= 85 THEN 1 ELSE 0 END AS is_peak_load_85,
    CASE WHEN (100 * occupied_beds / licensed_beds) >= 95 THEN 1 ELSE 0 END AS is_critical_95
FROM daily_occ;

COMMIT;
