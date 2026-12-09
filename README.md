# Project 14: Hospital Admissions and Bed Occupancy Dashboard

An industry-grade **Healthcare Operations & Capacity Analytics** project implementing end-to-end **date-handling ETL**, **length-of-stay (LOS) & midnight bed-census modeling**, **Oracle SQL star-schema & analytical queries** (verified 100% against executable SQLite SQL), **Power BI DAX / Power Query M build kit**, and a **self-contained interactive web dashboard** (`docs/index.html`).

---

## Verified Key Results (2025 Full-Year Window)

- **Data Quality Audit:** `15,032` raw admission rows -> `38` quarantined anomalies -> **`14,994` validated clean admissions**
- **Stay Breakdown:** `14,819` discharged stays (`2,206` same-day discharges with `LOS = 0 days`) + `175` active open inpatients (`discharge_date IS NULL`, censored at `2025-12-31`)
- **Overall Bed Occupancy Rate:** **`75.15%`** (`54,863` occupied bed-nights / `73,000` available bed-days across `200` licensed beds in `6` clinical departments)
- **Average Length of Stay (ALOS):** **`3.65 days`** (discharged stays: `3.6517 d` across both Python `pandas` and SQLite SQL)
- **Peak-Load & Surge Days:** **`69` days** exceeded the **85%** safe occupancy ceiling, including **`29` critical surge days (>=95%)**, peaking at **`99.50%`** (`199 / 200` beds) on `2025-01-13`..`2025-01-24`
- **Python vs. SQL Parity:** **`0` discrepancy** across `fact_admissions`, `fact_daily_bed_census`, SQLite aggregate views, and SQL interval range joins (`54,863` bed-nights)
- **Independent 20-Patient Verification:** **`20 / 20` sample patients** recomputed with pure Python scalar `datetime` arithmetic and reconciled against both `fact_admissions.csv` and SQLite `julianday()` (`reports/verification_20_patients.md`)

### Visual Highlights

| Daily Occupancy & Surge Trend | Department Occupancy vs. ALOS |
|---|---|
| ![Daily Occupancy Trend](reports/figures/daily_occupancy_trend.png) | ![Department Occupancy and ALOS](reports/figures/department_occupancy_and_alos.png) |

![Monthly Admissions and Occupancy](reports/figures/monthly_admissions_and_occupancy.png)

---

## Repository Structure

```text
hospital-admissions-bed-occupancy/
├── .gitignore
├── README.md
├── requirements.txt
├── streamlit_app.py                         # Optional Streamlit dashboard app
├── data/
│   ├── raw/
│   │   └── hospital_admissions_raw.csv      # 15,032 raw EHR rows w/ mixed formats & edge cases
│   └── processed/
│       ├── dim_date.csv                     # 365-day calendar dimension (2025)
│       ├── dim_department.csv               # 6 clinical departments (200 licensed beds)
│       ├── dim_ward_bed.csv                 # 12 wards / 200 physical beds
│       ├── dim_patient.csv                  # Patient demographics
│       ├── dim_diagnosis.csv                # ICD-10 diagnosis groups & severity tiers
│       ├── fact_admissions.csv              # 14,994 cleaned admissions + LOS & overlap flags
│       ├── fact_daily_bed_census.csv        # 2,190 daily (date x dept) midnight census rows
│       ├── dashboard_payload.json           # Pre-built JSON payload for dashboards
│       └── hospital_occupancy.db            # SQLite star-schema database
├── docs/
│   ├── index.html                           # Self-contained offline-capable Plotly dashboard
│   ├── plotly.min.js                        # Local Plotly bundle for zero-network file:// usage
│   ├── PROBLEM_STATEMENT_AND_KPIS.md        # Business context, KPI formulas & edge-case rules
│   └── STAR_SCHEMA.md                       # Kimball star schema & Mermaid ER diagram
├── notebooks/
│   └── hospital_admissions_eda.ipynb        # Exploratory analysis & SQLite verification notebook
├── powerbi/
│   ├── POWER_BI_GUIDE.md                    # Step-by-step .pbix relationship & visual build guide
│   ├── DAX_Measures.dax                     # Production DAX KPI & surge measures
│   ├── PowerQuery_M.pq                      # Power Query M date-parsing & LOS script
│   └── hospital_theme.json                  # Healthcare Executive Power BI JSON theme
├── reports/
│   ├── DATA_QUALITY_REPORT.md               # Raw-to-clean funnel & reconciliation audit
│   ├── INSIGHTS_SUMMARY.md                  # Executive findings & capacity recommendations
│   ├── DEMO_VIDEO_SCRIPT.md                 # 2-minute walkthrough script
│   ├── verification_20_patients.md          # 20-patient manual scalar LOS verification
│   ├── verification_20_patients.csv
│   ├── quarantined_raw_rows.csv             # 38 quarantined invalid/duplicate rows
│   ├── overlapping_stays_audit.csv          # Patient & bed overlap audit trail
│   └── figures/                             # High-res PNG charts
├── sql/
│   ├── oracle/
│   │   ├── 01_ddl_star_schema.sql           # Oracle 19c/21c/23ai DDL (tables, PK/FK, indexes)
│   │   ├── 02_hospital_admissions.ctl       # SQL*Loader control file
│   │   ├── 02_load_staging.sql              # Mixed-date parsing, overlap detection & census load
│   │   ├── 03_los_and_occupancy_queries.sql # ALOS, occupancy %, peak-load RANK() & overlaps
│   │   └── 04_views_and_kpi_summary.sql     # Reporting views for Power BI / BI tools
│   └── sqlite/
│       └── hospital_occupancy_queries.sql   # Executable SQLite query suite
├── src/
│   ├── generate_data.py                     # Deterministic generator with seeded edge cases
│   ├── admissions_pipeline.py               # ETL, date cleaning, overlap audit & SQLite parity
│   ├── verify_los_20_patients.py            # Independent 20-patient scalar verification
│   ├── build_dashboard.py                   # Compiles docs/index.html
│   └── build_notebook.py                    # Generates notebooks/hospital_admissions_eda.ipynb
└── tests/
    └── test_admissions_pipeline.py          # 7 automated unit & integration tests (unittest)
```

---

## Quickstart & How to Operate

### 1. Open the Interactive Dashboard Immediately
- **Direct Browser Link (Works Offline):** Open `docs/index.html` directly in any browser, or run a local web server:
  ```bash
  python3 -m http.server --directory docs 8014
  # Then visit http://localhost:8014
  ```
- **Optional Streamlit App:**
  ```bash
  pip install -r requirements.txt
  streamlit run streamlit_app.py
  ```

### 2. Re-run the Full ETL, Verification & Test Suite
```bash
# 1. Regenerate raw dataset, clean data, build star schema, verify SQLite parity & charts
python3 -m src.admissions_pipeline

# 2. Run 20-patient independent scalar LOS verification
python3 -m src.verify_los_20_patients

# 3. Rebuild interactive dashboard (docs/index.html) & Jupyter notebook
python3 -m src.build_dashboard
python3 -m src.build_notebook

# 4. Run all 7 automated unit & integration tests
python3 -m unittest discover -s tests -v

# 5. Execute standalone SQLite verification queries
sqlite3 data/processed/hospital_occupancy.db < sql/sqlite/hospital_occupancy_queries.sql
```

### 3. Build the Power BI (`.pbix`) Dashboard on Windows
Follow [`powerbi/POWER_BI_GUIDE.md`](powerbi/POWER_BI_GUIDE.md) to import `data/processed/*.csv` (or connect to the Oracle views in `sql/oracle/04_views_and_kpi_summary.sql`), paste the measures from [`powerbi/DAX_Measures.dax`](powerbi/DAX_Measures.dax), and apply [`powerbi/hospital_theme.json`](powerbi/hospital_theme.json).
