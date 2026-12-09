# Power BI Dashboard Build Guide (.pbix)

> **Note:** Native `.pbix` binaries are authored in Microsoft Power BI Desktop (Windows). This repository provides the complete star-schema CSVs (`data/processed/*.csv`), Oracle SQL views (`sql/oracle/04_views_and_kpi_summary.sql`), Power Query M script (`powerbi/PowerQuery_M.pq`), DAX measure definitions (`powerbi/DAX_Measures.dax`), and custom theme (`powerbi/hospital_theme.json`), plus a live interactive browser replica at `docs/index.html`.

---

## 1. Data Import & Star Schema Relationships

1. Open **Power BI Desktop** -> **Get Data** -> **Text/CSV** (or **Oracle Database** pointing to `vw_dept_occupancy_kpi` / `fact_admissions` & `fact_daily_bed_census`).
2. Import all 7 star-schema tables from `data/processed/`:
   - `dim_date.csv`
   - `dim_department.csv`
   - `dim_ward_bed.csv`
   - `dim_patient.csv`
   - `dim_diagnosis.csv`
   - `fact_admissions.csv`
   - `fact_daily_bed_census.csv`
3. Configure **1-to-Many (`1:*`) Single-Direction** relationships in **Model View**:
   - `dim_date[date_key]` -> `fact_admissions[admission_date_key]`
   - `dim_date[date_key]` -> `fact_daily_bed_census[date_key]`
   - `dim_department[department_id]` -> `fact_admissions[department_id]`
   - `dim_department[department_id]` -> `fact_daily_bed_census[department_id]`
   - `dim_department[department_id]` -> `dim_ward_bed[department_id]`
   - `dim_ward_bed[bed_id]` -> `fact_admissions[bed_id]`
   - `dim_patient[patient_id]` -> `fact_admissions[patient_id]`
   - `dim_diagnosis[diagnosis_code]` -> `fact_admissions[diagnosis_code]`
4. Mark `dim_date` as the **Date Table** (`full_date`) and sort `dim_date[month_name]` by `dim_date[month_num]`.
5. Apply `powerbi/hospital_theme.json` via **View -> Themes -> Browse for themes**.

---

## 2. Create DAX Measures

Create a dedicated `_Measures` table (`Enter Data`) and copy all measures from `powerbi/DAX_Measures.dax`, formatting:
- `Bed Occupancy %`, `Same-Day Discharge Rate %`, `Peak Daily Occupancy %`: **Percentage (2 decimals)**
- `ALOS (Discharged Days)`, `ALOS (All Stays Censored)`: **Decimal (2 decimals)**
- `Total Admissions`, `Discharged Stays`, `Active Open Inpatients`, `Same-Day Discharges`, `Peak-Load Days (>=85%)`: **Whole Number (`#,##0`)**

---

## 3. Recommended Report Pages, Slicers & Drill-Downs

### Page 1: Executive Bed Occupancy Overview
- **Top Slicers:**
  - `dim_department[department_name]` (Dropdown / Tile slicer)
  - `dim_date[year_month]` or `dim_date[month_name]` (Horizontal slicer)
  - `dim_ward_bed[bed_type]` & `fact_admissions[admission_type]`
- **6 KPI Cards:** `Total Admissions`, `Bed Occupancy %`, `ALOS (Discharged Days)`, `Same-Day Discharges`, `Active Open Inpatients`, `Peak-Load Days (>=85%)`
- **Line & Clustered Column Chart:** `dim_date[month_name]` on X-axis, `Total Admissions` (bars) & `Bed Occupancy %` (line) with a constant reference line at `0.85` (85% Safe Target).
- **Daily Occupancy Trend Line Chart:** `dim_date[full_date]` on X-axis, `Bed Occupancy %` on Y-axis, conditional marker highlight for `>=85%` and `>=95%`.
- **Clustered Bar Chart:** `dim_department[department_name]` vs `Bed Occupancy %` (colored dynamically using `[Occupancy Status Color]`) and `ALOS (Discharged Days)`.

### Page 2: Department -> Ward -> Diagnosis Drill-Down
- **Hierarchy Matrix / Drill-Down Bar Chart:** `dim_department[department_name]` -> `dim_ward_bed[ward_name]` -> `dim_diagnosis[diagnosis_name]` with `[Total Admissions]`, `[ALOS (Discharged Days)]`, `[Bed Occupancy %]`, and `[Total Inpatient Charges ($)]`.
- **Top Peak-Load Days Table:** `dim_date[full_date]`, `dim_date[day_name]`, `[Occupied Bed-Nights]`, `[Available Bed-Days]`, `[Bed Occupancy %]`, filtered to `[Bed Occupancy %] >= 0.85`, sorted descending.
- **Data Quality & Overlap Audit Table:** Filter `fact_admissions` where `overlap_patient_flag = 1` OR `overlap_bed_flag = 1` OR `same_day_flag = 1`.
