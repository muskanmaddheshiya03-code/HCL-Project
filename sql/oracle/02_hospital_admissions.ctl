-- =============================================================================
-- Project 14: Hospital Admissions and Bed Occupancy Dashboard
-- File: 02_hospital_admissions.ctl
-- Purpose: Oracle SQL*Loader Control File for raw hospital admissions CSV
-- Usage: sqlldr userid=user/pass@db control=02_hospital_admissions.ctl
-- =============================================================================

OPTIONS (SKIP=1, ERRORS=500, DIRECT=FALSE)
LOAD DATA
INFILE '../../data/raw/hospital_admissions_raw.csv'
BADFILE 'hospital_admissions_raw.bad'
DISCARDFILE 'hospital_admissions_raw.dsc'
TRUNCATE INTO TABLE stg_hospital_admissions
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    admission_id       CHAR(30),
    patient_id         CHAR(30),
    patient_age        INTEGER EXTERNAL,
    patient_gender     CHAR(20),
    insurance_type     CHAR(30),
    department_name    CHAR(100),
    ward_name          CHAR(60),
    bed_id             CHAR(30),
    admission_date_raw CHAR(40),
    discharge_date_raw CHAR(40),
    admission_type     CHAR(30),
    discharge_status   CHAR(40),
    diagnosis_code     CHAR(20),
    diagnosis_name     CHAR(150),
    icd_category       CHAR(60),
    severity_tier      CHAR(20),
    total_charge_usd   DECIMAL EXTERNAL
)
