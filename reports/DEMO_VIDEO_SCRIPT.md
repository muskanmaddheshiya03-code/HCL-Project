# 2-Minute Demo Video Walkthrough Script

1. **0:00 – 0:25 | Business Context & Star Schema**
   - Show `docs/PROBLEM_STATEMENT_AND_KPIS.md` and `docs/STAR_SCHEMA.md`.
   - Explain the 200-bed, 6-department hospital scope, midnight census convention, and KPI definitions.
2. **0:25 – 0:55 | Python Date Handling & Data Quality Audit**
   - Show `src/admissions_pipeline.py` and `reports/DATA_QUALITY_REPORT.md`.
   - Highlight the 4 test-case safeguards: mixed date parsing, same-day discharges (`LOS = 0`), active open stays vs. stale missing discharge quarantine, and patient/bed overlapping stay detection.
3. **0:55 – 1:25 | Oracle SQL & 20-Patient Verification**
   - Walk through `sql/oracle/01_ddl_star_schema.sql` and `03_los_and_occupancy_queries.sql`.
   - Show `reports/verification_20_patients.md` proving 20/20 scalar parity across raw Python, `fact_admissions.csv`, and SQLite SQL.
4. **1:25 – 2:00 | Interactive Dashboard & Insights**
   - Open `docs/index.html` in the browser.
   - Filter by `ICU / Critical Care` and `2025-01` / `2025-12` slicers, inspect peak-load surge days (`>=85%`, `>=95%`), drill down to wards & diagnoses, and summarize staffing recommendations from `reports/INSIGHTS_SUMMARY.md`.
