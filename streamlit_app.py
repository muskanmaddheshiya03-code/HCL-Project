"""Optional Streamlit Dashboard for Hospital Admissions & Bed Occupancy."""

from __future__ import annotations

from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data" / "processed"

st.set_page_config(
    page_title="Hospital Admissions & Bed Occupancy",
    page_icon="🏥",
    layout="wide",
)


@st.cache_data
def load_data():
    fa = pd.read_csv(DATA_DIR / "fact_admissions.csv")
    dc = pd.read_csv(DATA_DIR / "fact_daily_bed_census.csv")
    dep = pd.read_csv(DATA_DIR / "dim_department.csv")
    wb = pd.read_csv(DATA_DIR / "dim_ward_bed.csv")
    diag = pd.read_csv(DATA_DIR / "dim_diagnosis.csv")

    fa = (
        fa.merge(dep[["department_id", "department_name"]], on="department_id", how="left")
        .merge(wb[["bed_id", "ward_name", "bed_type"]], on="bed_id", how="left")
        .merge(diag[["diagnosis_code", "diagnosis_name", "severity_tier"]], on="diagnosis_code", how="left")
    )
    fa["year_month"] = fa["admission_date"].str.slice(0, 7)

    dc = dc.merge(dep[["department_id", "department_name"]], on="department_id", how="left")
    dc["year_month"] = dc["full_date"].str.slice(0, 7)
    return fa, dc, dep


fa, dc, dep = load_data()

st.title("Hospital Admissions & Bed Occupancy Dashboard (2025)")
st.caption("200 Licensed Beds across 6 Clinical Departments | Python + Oracle SQL + Power BI Model")

with st.sidebar:
    st.header("Slicers")
    dept_choice = st.selectbox("Department", ["All Departments"] + sorted(dep["department_name"].tolist()))
    month_choice = st.selectbox("Month", ["All Months"] + sorted(dc["year_month"].unique().tolist()))
    status_choice = st.selectbox("Stay Status", ["All Stays", "Discharged Only", "Active Open Only", "Same-Day Only"])

f_adm = fa.copy()
f_cen = dc.copy()
if dept_choice != "All Departments":
    f_adm = f_adm[f_adm["department_name"] == dept_choice]
    f_cen = f_cen[f_cen["department_name"] == dept_choice]
if month_choice != "All Months":
    f_adm = f_adm[f_adm["year_month"] == month_choice]
    f_cen = f_cen[f_cen["year_month"] == month_choice]
if status_choice == "Discharged Only":
    f_adm = f_adm[f_adm["is_open_stay"] == 0]
elif status_choice == "Active Open Only":
    f_adm = f_adm[f_adm["is_open_stay"] == 1]
elif status_choice == "Same-Day Only":
    f_adm = f_adm[f_adm["same_day_flag"] == 1]

daily = f_cen.groupby("full_date", as_index=False).agg({"occupied_beds": "sum", "licensed_beds": "sum"})
daily["occupancy_pct"] = 100.0 * daily["occupied_beds"] / daily["licensed_beds"]

occ_pct = 100.0 * daily["occupied_beds"].sum() / daily["licensed_beds"].sum() if len(daily) else 0.0
discharged = f_adm[f_adm["is_open_stay"] == 0]
alos_disc = discharged["los_days"].mean() if len(discharged) else 0.0
peak_days = int((daily["occupancy_pct"] >= 85.0).sum())

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Total Admissions", f"{len(f_adm):,}")
c2.metric("Bed Occupancy %", f"{occ_pct:.2f}%")
c3.metric("ALOS (Discharged)", f"{alos_disc:.2f} d")
c4.metric("Same-Day Discharges", f"{int((f_adm['same_day_flag'] == 1).sum()):,}")
c5.metric("Peak-Load Days (>=85%)", f"{peak_days:,}")

fig_daily = px.line(daily, x="full_date", y="occupancy_pct", title="Daily Bed Occupancy (%)")
fig_daily.add_hline(y=85.0, line_dash="dash", line_color="orange", annotation_text="85% Target")
fig_daily.add_hline(y=95.0, line_dash="dot", line_color="red", annotation_text="95% Surge")
st.plotly_chart(fig_daily, use_container_width=True)
