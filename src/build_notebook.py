"""Generate reproducible EDA & Verification Notebook at notebooks/hospital_admissions_eda.ipynb."""

from __future__ import annotations

from pathlib import Path
import nbformat as nbf


BASE_DIR = Path(__file__).resolve().parents[1]
NB_PATH = BASE_DIR / "notebooks" / "hospital_admissions_eda.ipynb"


def build_notebook() -> Path:
    nb = nbf.v4.new_notebook()
    cells = [
        nbf.v4.new_markdown_cell(
            "# Project 14: Hospital Admissions & Bed Occupancy Analysis (2025)\n\n"
            "End-to-end exploratory analysis, date-handling audit, LOS verification, "
            "and bed occupancy reconciliation across Python (`pandas`), SQLite, and Oracle SQL."
        ),
        nbf.v4.new_code_cell(
            "import sqlite3\n"
            "import pandas as pd\n"
            "import matplotlib.pyplot as plt\n\n"
            "raw_df = pd.read_csv('../data/raw/hospital_admissions_raw.csv', dtype=str)\n"
            "fact_adm = pd.read_csv('../data/processed/fact_admissions.csv')\n"
            "fact_census = pd.read_csv('../data/processed/fact_daily_bed_census.csv')\n"
            "dim_dept = pd.read_csv('../data/processed/dim_department.csv')\n"
            "dim_date = pd.read_csv('../data/processed/dim_date.csv')\n\n"
            "print(f'Raw rows: {len(raw_df):,} | Clean admissions: {len(fact_adm):,} | Daily census rows: {len(fact_census):,}')"
        ),
        nbf.v4.new_markdown_cell(
            "## 1. Key Edge-Case Audit: Same-Day Discharges, Open Stays & Overlaps"
        ),
        nbf.v4.new_code_cell(
            "print('Same-day discharges (LOS=0):', int((fact_adm['same_day_flag'] == 1).sum()))\n"
            "print('Active open stays (2025-12-31):', int((fact_adm['is_open_stay'] == 1).sum()))\n"
            "print('Cross-dept patient overlap flags:', int((fact_adm['overlap_patient_flag'] == 1).sum()))\n"
            "print('Double-booked bed overlap flags:', int((fact_adm['overlap_bed_flag'] == 1).sum()))\n"
            "fact_adm[['admission_id', 'patient_id', 'admission_date', 'discharge_date', 'los_days', 'same_day_flag', 'is_open_stay']].head(10)"
        ),
        nbf.v4.new_markdown_cell("## 2. Department Occupancy & ALOS Summary"),
        nbf.v4.new_code_cell(
            "dept_summary = (\n"
            "    fact_adm.merge(dim_dept, on='department_id')\n"
            "    .groupby(['department_name', 'licensed_beds'], as_index=False)\n"
            "    .agg(\n"
            "        admissions=('admission_id', 'count'),\n"
            "        same_day=('same_day_flag', 'sum'),\n"
            "        occupied_nights=('census_nights_2025', 'sum'),\n"
            "    )\n"
            ")\n"
            "alos_disc = (\n"
            "    fact_adm[fact_adm['is_open_stay'] == 0]\n"
            "    .merge(dim_dept, on='department_id')\n"
            "    .groupby('department_name', as_index=False)['los_days'].mean()\n"
            "    .rename(columns={'los_days': 'alos_discharged'})\n"
            ")\n"
            "dept_summary = dept_summary.merge(alos_disc, on='department_name')\n"
            "dept_summary['occupancy_pct'] = (100.0 * dept_summary['occupied_nights'] / (dept_summary['licensed_beds'] * 365)).round(2)\n"
            "dept_summary.sort_values('occupancy_pct', ascending=False)"
        ),
        nbf.v4.new_markdown_cell("## 3. SQLite Parity Check & Top 10 Peak-Load Days"),
        nbf.v4.new_code_cell(
            "conn = sqlite3.connect('../data/processed/hospital_occupancy.db')\n"
            "peak_days = pd.read_sql_query(\n"
            "    'SELECT full_date, day_name, total_occupied_beds, total_licensed_beds, occupancy_pct '\n"
            "    'FROM vw_hospital_daily_occupancy WHERE occupancy_pct >= 85.0 '\n"
            "    'ORDER BY occupancy_pct DESC, full_date ASC LIMIT 10',\n"
            "    conn,\n"
            ")\n"
            "conn.close()\n"
            "peak_days"
        ),
    ]
    nb["cells"] = cells
    NB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(NB_PATH, "w", encoding="utf-8") as fh:
        nbf.write(nb, fh)
    print(f"Created notebook -> {NB_PATH}")
    return NB_PATH


if __name__ == "__main__":
    build_notebook()
