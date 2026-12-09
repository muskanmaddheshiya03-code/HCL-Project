-- =============================================================================
-- Project 14: Hospital Admissions and Bed Occupancy Dashboard
-- File: 01_ddl_star_schema.sql
-- Target: Oracle Database 19c / 21c / 23ai
-- Purpose: Staging table + Kimball Star Schema DDL (Dimensions & Fact Tables)
-- =============================================================================

-- Staging Table for Raw EHR CSV Load (via SQL*Loader)
CREATE TABLE stg_hospital_admissions (
    admission_id       VARCHAR2(30),
    patient_id         VARCHAR2(30),
    patient_age        NUMBER(3),
    patient_gender     VARCHAR2(20),
    insurance_type     VARCHAR2(30),
    department_name    VARCHAR2(100),
    ward_name          VARCHAR2(60),
    bed_id             VARCHAR2(30),
    admission_date_raw VARCHAR2(40),
    discharge_date_raw VARCHAR2(40),
    admission_type     VARCHAR2(30),
    discharge_status   VARCHAR2(40),
    diagnosis_code     VARCHAR2(20),
    diagnosis_name     VARCHAR2(150),
    icd_category       VARCHAR2(60),
    severity_tier      VARCHAR2(20),
    total_charge_usd   NUMBER(12, 2)
);

-- 1. Calendar Dimension
CREATE TABLE dim_date (
    date_key      NUMBER(8)     NOT NULL,
    full_date     DATE          NOT NULL,
    year_num      NUMBER(4)     NOT NULL,
    quarter_num   NUMBER(1)     NOT NULL,
    month_num     NUMBER(2)     NOT NULL,
    month_name    VARCHAR2(10)  NOT NULL,
    year_month    VARCHAR2(7)   NOT NULL,
    week_of_year  NUMBER(2)     NOT NULL,
    day_of_month  NUMBER(2)     NOT NULL,
    day_name      VARCHAR2(10)  NOT NULL,
    is_weekend    NUMBER(1)     DEFAULT 0 NOT NULL,
    CONSTRAINT pk_dim_date PRIMARY KEY (date_key),
    CONSTRAINT uq_dim_date_full UNIQUE (full_date)
);

-- 2. Clinical Department Dimension
CREATE TABLE dim_department (
    department_id         VARCHAR2(20)  NOT NULL,
    department_name       VARCHAR2(80)  NOT NULL,
    clinical_division     VARCHAR2(40)  NOT NULL,
    licensed_beds         NUMBER(4)     NOT NULL,
    target_occupancy_pct  NUMBER(5, 2)  DEFAULT 85.00 NOT NULL,
    CONSTRAINT pk_dim_department PRIMARY KEY (department_id),
    CONSTRAINT uq_dim_dept_name UNIQUE (department_name)
);

-- 3. Ward & Physical Bed Dimension
CREATE TABLE dim_ward_bed (
    bed_id         VARCHAR2(20) NOT NULL,
    ward_name      VARCHAR2(60) NOT NULL,
    department_id  VARCHAR2(20) NOT NULL,
    bed_type       VARCHAR2(30) NOT NULL,
    wing           VARCHAR2(40) NOT NULL,
    CONSTRAINT pk_dim_ward_bed PRIMARY KEY (bed_id),
    CONSTRAINT fk_bed_dept FOREIGN KEY (department_id) REFERENCES dim_department (department_id)
);

-- 4. Patient Dimension
CREATE TABLE dim_patient (
    patient_id      VARCHAR2(30) NOT NULL,
    age             NUMBER(3)    NOT NULL,
    age_group       VARCHAR2(30) NOT NULL,
    gender          VARCHAR2(20) NOT NULL,
    insurance_type  VARCHAR2(30) NOT NULL,
    CONSTRAINT pk_dim_patient PRIMARY KEY (patient_id)
);

-- 5. Diagnosis Dimension
CREATE TABLE dim_diagnosis (
    diagnosis_code  VARCHAR2(20)  NOT NULL,
    diagnosis_name  VARCHAR2(150) NOT NULL,
    icd_category    VARCHAR2(60)  NOT NULL,
    severity_tier   VARCHAR2(20)  NOT NULL,
    CONSTRAINT pk_dim_diagnosis PRIMARY KEY (diagnosis_code)
);

-- 6. Admissions Fact Table
CREATE TABLE fact_admissions (
    admission_id              VARCHAR2(30)  NOT NULL,
    patient_id                VARCHAR2(30)  NOT NULL,
    department_id             VARCHAR2(20)  NOT NULL,
    bed_id                    VARCHAR2(20)  NOT NULL,
    diagnosis_code            VARCHAR2(20)  NOT NULL,
    admission_date_key        NUMBER(8)     NOT NULL,
    discharge_date_key        NUMBER(8)     NULL,
    admission_date            DATE          NOT NULL,
    discharge_date            DATE          NULL,
    effective_discharge_date  DATE          NOT NULL,
    census_end_exclusive      DATE          NOT NULL,
    admission_type            VARCHAR2(30)  NOT NULL,
    discharge_status          VARCHAR2(40)  NOT NULL,
    los_days                  NUMBER(5)     NOT NULL,
    census_nights_2025        NUMBER(5)     NOT NULL,
    same_day_flag             NUMBER(1)     DEFAULT 0 NOT NULL,
    is_open_stay              NUMBER(1)     DEFAULT 0 NOT NULL,
    overlap_patient_flag      NUMBER(1)     DEFAULT 0 NOT NULL,
    overlap_bed_flag          NUMBER(1)     DEFAULT 0 NOT NULL,
    total_charge_usd          NUMBER(12, 2) NOT NULL,
    CONSTRAINT pk_fact_admissions PRIMARY KEY (admission_id),
    CONSTRAINT fk_fa_patient   FOREIGN KEY (patient_id)         REFERENCES dim_patient (patient_id),
    CONSTRAINT fk_fa_dept      FOREIGN KEY (department_id)      REFERENCES dim_department (department_id),
    CONSTRAINT fk_fa_bed       FOREIGN KEY (bed_id)             REFERENCES dim_ward_bed (bed_id),
    CONSTRAINT fk_fa_diag      FOREIGN KEY (diagnosis_code)     REFERENCES dim_diagnosis (diagnosis_code),
    CONSTRAINT fk_fa_adm_date  FOREIGN KEY (admission_date_key) REFERENCES dim_date (date_key),
    CONSTRAINT chk_fa_los      CHECK (los_days >= 0)
);

-- 7. Daily Bed Census Fact Table
CREATE TABLE fact_daily_bed_census (
    date_key          NUMBER(8)    NOT NULL,
    department_id     VARCHAR2(20) NOT NULL,
    full_date         DATE         NOT NULL,
    licensed_beds     NUMBER(4)    NOT NULL,
    occupied_beds     NUMBER(4)    NOT NULL,
    same_day_cases    NUMBER(4)    NOT NULL,
    admissions_count  NUMBER(4)    NOT NULL,
    discharges_count  NUMBER(4)    NOT NULL,
    occupancy_pct     NUMBER(6, 2) NOT NULL,
    is_peak_load_85   NUMBER(1)    DEFAULT 0 NOT NULL,
    is_critical_95    NUMBER(1)    DEFAULT 0 NOT NULL,
    CONSTRAINT pk_fact_daily_census PRIMARY KEY (date_key, department_id),
    CONSTRAINT fk_fdc_date FOREIGN KEY (date_key)      REFERENCES dim_date (date_key),
    CONSTRAINT fk_fdc_dept FOREIGN KEY (department_id) REFERENCES dim_department (department_id)
);

-- Performance Indexes
CREATE INDEX idx_fa_dept_date ON fact_admissions (department_id, admission_date);
CREATE INDEX idx_fa_patient_dates ON fact_admissions (patient_id, admission_date, census_end_exclusive);
CREATE INDEX idx_fa_bed_dates ON fact_admissions (bed_id, admission_date, census_end_exclusive);
CREATE INDEX idx_fdc_occ_pct ON fact_daily_bed_census (occupancy_pct DESC);
