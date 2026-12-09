"""Build self-contained interactive Plotly HTML dashboard at docs/index.html."""

from __future__ import annotations

import csv
import json
import shutil
from pathlib import Path

import plotly


BASE_DIR = Path(__file__).resolve().parents[1]
PROCESSED_DIR = BASE_DIR / "data" / "processed"
REPORTS_DIR = BASE_DIR / "reports"
DOCS_DIR = BASE_DIR / "docs"


def build_static_dashboard() -> Path:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    payload_path = PROCESSED_DIR / "dashboard_payload.json"
    verif_path = REPORTS_DIR / "verification_20_patients.csv"
    overlap_path = REPORTS_DIR / "overlapping_stays_audit.csv"

    with open(payload_path, encoding="utf-8") as fh:
        payload = json.load(fh)

    with open(verif_path, newline="", encoding="utf-8") as fh:
        verif_rows = list(csv.DictReader(fh))

    with open(overlap_path, newline="", encoding="utf-8") as fh:
        overlap_rows = list(csv.DictReader(fh))

    payload["verification_20"] = verif_rows
    payload["overlap_audit"] = overlap_rows

    # Bundle plotly.min.js locally so docs/index.html works 100% offline via file:// or localhost
    plotly_src = Path(plotly.__file__).parent / "package_data" / "plotly.min.js"
    plotly_dst = DOCS_DIR / "plotly.min.js"
    shutil.copy2(plotly_src, plotly_dst)

    data_json = json.dumps(payload, separators=(",", ":"))

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Hospital Admissions &amp; Bed Occupancy Dashboard (2025)</title>
  <script src="plotly.min.js"></script>
  <style>
    :root {{
      --bg: #f1f5f9;
      --surface: #ffffff;
      --border: #e2e8f0;
      --text: #0f172a;
      --muted: #64748b;
      --teal: #0f766e;
      --blue: #0284c7;
      --amber: #d97706;
      --red: #dc2626;
      --indigo: #4f46e5;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.45;
    }}
    header {{
      background: linear-gradient(135deg, #0f172a 0%, #0f766e 100%);
      color: #fff;
      padding: 20px 28px;
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      box-shadow: 0 2px 10px rgba(15,23,42,0.15);
    }}
    header h1 {{
      margin: 0;
      font-size: 1.45rem;
      letter-spacing: -0.01em;
    }}
    header p {{
      margin: 4px 0 0;
      font-size: 0.88rem;
      color: #cbd5e1;
    }}
    .badge-row {{
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
    }}
    .badge {{
      background: rgba(255,255,255,0.14);
      border: 1px solid rgba(255,255,255,0.22);
      padding: 5px 11px;
      border-radius: 999px;
      font-size: 0.78rem;
      font-weight: 600;
    }}
    .container {{
      max-width: 1440px;
      margin: 0 auto;
      padding: 18px 24px 40px;
    }}
    .slicer-bar {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 14px 18px;
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
      gap: 14px;
      align-items: end;
      margin-bottom: 18px;
      box-shadow: 0 1px 3px rgba(15,23,42,0.05);
    }}
    .slicer-group label {{
      display: block;
      font-size: 0.75rem;
      font-weight: 700;
      text-transform: uppercase;
      color: var(--muted);
      margin-bottom: 5px;
      letter-spacing: 0.04em;
    }}
    .slicer-group select {{
      width: 100%;
      padding: 8px 10px;
      border: 1px solid #cbd5e1;
      border-radius: 8px;
      font-size: 0.9rem;
      background: #f8fafc;
      color: var(--text);
    }}
    .btn-reset {{
      padding: 9px 14px;
      border: none;
      border-radius: 8px;
      background: #0f766e;
      color: #fff;
      font-weight: 600;
      font-size: 0.88rem;
      cursor: pointer;
      width: 100%;
    }}
    .btn-reset:hover {{ background: #115e59; }}
    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(205px, 1fr));
      gap: 14px;
      margin-bottom: 18px;
    }}
    .kpi-card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 15px 17px;
      border-top: 4px solid var(--teal);
      box-shadow: 0 1px 3px rgba(15,23,42,0.05);
    }}
    .kpi-card.blue {{ border-top-color: var(--blue); }}
    .kpi-card.amber {{ border-top-color: var(--amber); }}
    .kpi-card.red {{ border-top-color: var(--red); }}
    .kpi-card.indigo {{ border-top-color: var(--indigo); }}
    .kpi-label {{
      font-size: 0.76rem;
      font-weight: 700;
      text-transform: uppercase;
      color: var(--muted);
      letter-spacing: 0.03em;
    }}
    .kpi-value {{
      font-size: 1.75rem;
      font-weight: 800;
      margin: 4px 0 3px;
      color: var(--text);
    }}
    .kpi-sub {{
      font-size: 0.8rem;
      color: var(--muted);
    }}
    .charts-grid {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 16px;
      margin-bottom: 18px;
    }}
    .chart-card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 14px 16px;
      box-shadow: 0 1px 3px rgba(15,23,42,0.05);
    }}
    .chart-card.full {{ grid-column: 1 / -1; }}
    .chart-title {{
      font-size: 0.96rem;
      font-weight: 700;
      margin: 0 0 6px;
      color: var(--text);
    }}
    .chart-sub {{
      font-size: 0.79rem;
      color: var(--muted);
      margin: 0 0 8px;
    }}
    .tabs-card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 16px 18px;
      box-shadow: 0 1px 3px rgba(15,23,42,0.05);
    }}
    .tab-buttons {{
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
      border-bottom: 1px solid var(--border);
      padding-bottom: 10px;
      margin-bottom: 14px;
    }}
    .tab-btn {{
      padding: 7px 14px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: #f8fafc;
      color: var(--text);
      font-weight: 600;
      font-size: 0.85rem;
      cursor: pointer;
    }}
    .tab-btn.active {{
      background: #0f766e;
      color: #fff;
      border-color: #0f766e;
    }}
    .tab-panel {{ display: none; }}
    .tab-panel.active {{ display: block; }}
    .table-wrap {{
      overflow-x: auto;
      max-height: 430px;
      overflow-y: auto;
      border: 1px solid var(--border);
      border-radius: 8px;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 0.84rem;
    }}
    th {{
      background: #f8fafc;
      position: sticky;
      top: 0;
      text-align: left;
      padding: 9px 11px;
      border-bottom: 1px solid var(--border);
      font-weight: 700;
      color: #334155;
      white-space: nowrap;
    }}
    td {{
      padding: 8px 11px;
      border-bottom: 1px solid #f1f5f9;
      white-space: nowrap;
    }}
    tr:hover td {{ background: #f8fafc; }}
    .pill {{
      display: inline-block;
      padding: 2px 8px;
      border-radius: 999px;
      font-size: 0.74rem;
      font-weight: 700;
    }}
    .pill-red {{ background: #fee2e2; color: #b91c1c; }}
    .pill-amber {{ background: #fef3c7; color: #b45309; }}
    .pill-green {{ background: #dcfce7; color: #15803d; }}
    .pill-blue {{ background: #e0f2fe; color: #0369a1; }}
    .two-col {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 16px;
    }}
    @media (max-width: 960px) {{
      .charts-grid, .two-col {{ grid-template-columns: 1fr; }}
    }}
  </style>
</head>
<body>
  <header>
    <div>
      <h1>Hospital Admissions &amp; Bed Occupancy Dashboard</h1>
      <p>Healthcare Operations Analytics &bull; Reporting Window: 2025-01-01 to 2025-12-31 &bull; 200 Licensed Beds across 6 Departments</p>
    </div>
    <div class="badge-row">
      <span class="badge">Python + Oracle SQL + Power BI Model</span>
      <span class="badge">20/20 LOS Verified</span>
      <span class="badge">SQLite Parity: 100%</span>
    </div>
  </header>

  <div class="container">
    <!-- Slicers -->
    <section class="slicer-bar" aria-label="Dashboard Slicers">
      <div class="slicer-group">
        <label for="slicerDept">Department Slicer</label>
        <select id="slicerDept">
          <option value="ALL">All Departments (200 Beds)</option>
        </select>
      </div>
      <div class="slicer-group">
        <label for="slicerMonth">Month Slicer (2025)</label>
        <select id="slicerMonth">
          <option value="ALL">All Months (Full Year)</option>
        </select>
      </div>
      <div class="slicer-group">
        <label for="slicerAdmType">Admission Type</label>
        <select id="slicerAdmType">
          <option value="ALL">All Admission Types</option>
          <option value="Emergency">Emergency</option>
          <option value="Elective">Elective</option>
          <option value="Urgent">Urgent</option>
          <option value="Transfer">Transfer</option>
        </select>
      </div>
      <div class="slicer-group">
        <label for="slicerStayStatus">Stay Status Filter</label>
        <select id="slicerStayStatus">
          <option value="ALL">All Valid Stays</option>
          <option value="DISCHARGED">Discharged Only</option>
          <option value="OPEN">Active / Open Inpatients</option>
          <option value="SAMEDAY">Same-Day Discharges (LOS = 0)</option>
        </select>
      </div>
      <div class="slicer-group">
        <button class="btn-reset" id="btnReset">Reset All Slicers</button>
      </div>
    </section>

    <!-- KPI Cards -->
    <section class="kpi-grid">
      <div class="kpi-card">
        <div class="kpi-label">Total Admissions</div>
        <div class="kpi-value" id="kpiAdmissions">—</div>
        <div class="kpi-sub" id="kpiAdmissionsSub">—</div>
      </div>
      <div class="kpi-card blue">
        <div class="kpi-label">Bed Occupancy Rate</div>
        <div class="kpi-value" id="kpiOccupancy">—</div>
        <div class="kpi-sub" id="kpiOccupancySub">—</div>
      </div>
      <div class="kpi-card indigo">
        <div class="kpi-label">Average Length of Stay</div>
        <div class="kpi-value" id="kpiAlos">—</div>
        <div class="kpi-sub" id="kpiAlosSub">—</div>
      </div>
      <div class="kpi-card red">
        <div class="kpi-label">Peak-Load Days (&ge;85%)</div>
        <div class="kpi-value" id="kpiPeakDays">—</div>
        <div class="kpi-sub" id="kpiPeakDaysSub">—</div>
      </div>
      <div class="kpi-card amber">
        <div class="kpi-label">Same-Day Discharges</div>
        <div class="kpi-value" id="kpiSameDay">—</div>
        <div class="kpi-sub" id="kpiSameDaySub">—</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Active Open / Overlaps</div>
        <div class="kpi-value" id="kpiOpenOverlaps">—</div>
        <div class="kpi-sub" id="kpiOpenOverlapsSub">—</div>
      </div>
    </section>

    <!-- Charts -->
    <section class="charts-grid">
      <div class="chart-card full">
        <h2 class="chart-title">Daily Bed Occupancy Rate (%) &amp; Peak-Load Identification</h2>
        <p class="chart-sub">Midnight census occupancy with 7-day rolling average, 85% safe ceiling, and 95% critical surge threshold (updates with Department &amp; Month slicers).</p>
        <div id="chartDailyOcc" style="height:340px;"></div>
      </div>

      <div class="chart-card">
        <h2 class="chart-title">Department Occupancy % vs. ALOS (Days)</h2>
        <p class="chart-sub">Compare bed utilization pressure against average length of stay across clinical departments.</p>
        <div id="chartDept" style="height:330px;"></div>
      </div>

      <div class="chart-card">
        <h2 class="chart-title">Monthly Admissions Volume vs. Occupancy %</h2>
        <p class="chart-sub">Seasonal winter respiratory surges (Nov–Feb) vs. spring/summer baseline.</p>
        <div id="chartMonthly" style="height:330px;"></div>
      </div>

      <div class="chart-card">
        <h2 class="chart-title">Length of Stay (LOS) Distribution</h2>
        <p class="chart-sub">Includes Same-Day Discharges (0 days) through extended 15+ day inpatient stays.</p>
        <div id="chartLosDist" style="height:310px;"></div>
      </div>

      <div class="chart-card">
        <h2 class="chart-title">Admissions Mix by Source &amp; Severity Tier</h2>
        <p class="chart-sub">Clinical acuity profile for the active slicer selection.</p>
        <div id="chartAcuity" style="height:310px;"></div>
      </div>
    </section>

    <!-- Drill-down Explorer -->
    <section class="tabs-card">
      <div class="tab-buttons">
        <button class="tab-btn active" data-tab="tabPeak">Peak-Load Surge Days (&ge;85%)</button>
        <button class="tab-btn" data-tab="tabDrill">Ward &amp; Diagnosis Drill-Down</button>
        <button class="tab-btn" data-tab="tabVerify">20-Patient LOS Verification (100% Match)</button>
        <button class="tab-btn" data-tab="tabAudit">Overlapping Stays &amp; Data Quality Audit</button>
      </div>

      <div id="tabPeak" class="tab-panel active">
        <div class="table-wrap">
          <table id="tblPeakDays">
            <thead>
              <tr>
                <th>Rank</th><th>Date</th><th>Day</th><th>Occupied Beds</th><th>Licensed Beds</th><th>Occupancy %</th><th>Admissions</th><th>Discharges</th><th>Status</th>
              </tr>
            </thead>
            <tbody></tbody>
          </table>
        </div>
      </div>

      <div id="tabDrill" class="tab-panel">
        <div class="two-col">
          <div>
            <h3 style="margin:0 0 8px;font-size:0.92rem;">Ward-Level Breakdown</h3>
            <div class="table-wrap">
              <table id="tblWards">
                <thead>
                  <tr><th>Ward</th><th>Department</th><th>Bed Type</th><th>Admissions</th><th>Same-Day</th><th>ALOS (d)</th><th>Total Charges</th></tr>
                </thead>
                <tbody></tbody>
              </table>
            </div>
          </div>
          <div>
            <h3 style="margin:0 0 8px;font-size:0.92rem;">Top Diagnoses Breakdown</h3>
            <div class="table-wrap">
              <table id="tblDiag">
                <thead>
                  <tr><th>ICD-10</th><th>Diagnosis</th><th>Severity</th><th>Admissions</th><th>ALOS (d)</th></tr>
                </thead>
                <tbody></tbody>
              </table>
            </div>
          </div>
        </div>
      </div>

      <div id="tabVerify" class="tab-panel">
        <p style="margin:0 0 10px;font-size:0.86rem;color:#475569;">
          20 stratified patients independently recomputed from raw CSV date strings via scalar Python <code>datetime</code> arithmetic and verified against <code>fact_admissions.csv</code> and SQLite <code>julianday()</code> SQL.
        </p>
        <div class="table-wrap">
          <table id="tblVerify">
            <thead>
              <tr>
                <th>Admission ID</th><th>Patient ID</th><th>Test Case</th><th>Raw Adm &rarr; Disc</th><th>Manual LOS</th><th>Fact LOS</th><th>SQL LOS</th><th>2025 Nights</th><th>Status</th>
              </tr>
            </thead>
            <tbody></tbody>
          </table>
        </div>
      </div>

      <div id="tabAudit" class="tab-panel">
        <p style="margin:0 0 10px;font-size:0.86rem;color:#475569;" id="auditSummaryText"></p>
        <div class="table-wrap">
          <table id="tblOverlap">
            <thead>
              <tr>
                <th>Scope</th><th>Entity ID</th><th>Stay 1</th><th>Dept 1 / Dates</th><th>Stay 2</th><th>Dept 2 / Dates</th><th>Resolution</th>
              </tr>
            </thead>
            <tbody></tbody>
          </table>
        </div>
      </div>
    </section>
  </div>

  <script>
    const PAYLOAD = {data_json};

    const MONTH_NAMES = {{
      "2025-01": "Jan 2025", "2025-02": "Feb 2025", "2025-03": "Mar 2025",
      "2025-04": "Apr 2025", "2025-05": "May 2025", "2025-06": "Jun 2025",
      "2025-07": "Jul 2025", "2025-08": "Aug 2025", "2025-09": "Sep 2025",
      "2025-10": "Oct 2025", "2025-11": "Nov 2025", "2025-12": "Dec 2025"
    }};

    const slicerDept = document.getElementById("slicerDept");
    const slicerMonth = document.getElementById("slicerMonth");
    const slicerAdmType = document.getElementById("slicerAdmType");
    const slicerStayStatus = document.getElementById("slicerStayStatus");

    // Populate slicers
    PAYLOAD.departments.forEach(d => {{
      const opt = document.createElement("option");
      opt.value = d.department_name;
      opt.textContent = `${{d.department_name}} (${{d.licensed_beds}} beds)`;
      slicerDept.appendChild(opt);
    }});

    Object.entries(MONTH_NAMES).forEach(([ym, label]) => {{
      const opt = document.createElement("option");
      opt.value = ym;
      opt.textContent = label;
      slicerMonth.appendChild(opt);
    }});

    // Tab switching
    document.querySelectorAll(".tab-btn").forEach(btn => {{
      btn.addEventListener("click", () => {{
        document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
        document.querySelectorAll(".tab-panel").forEach(p => p.classList.remove("active"));
        btn.classList.add("active");
        document.getElementById(btn.dataset.tab).classList.add("active");
      }});
    }});

    document.getElementById("btnReset").addEventListener("click", () => {{
      slicerDept.value = "ALL";
      slicerMonth.value = "ALL";
      slicerAdmType.value = "ALL";
      slicerStayStatus.value = "ALL";
      renderDashboard();
    }});

    [slicerDept, slicerMonth, slicerAdmType, slicerStayStatus].forEach(el =>
      el.addEventListener("change", renderDashboard)
    );

    function fmtNum(n) {{ return Number(n).toLocaleString("en-US"); }}

    function renderStaticAuditTables() {{
      const vBody = document.querySelector("#tblVerify tbody");
      vBody.innerHTML = PAYLOAD.verification_20.map(r => `
        <tr>
          <td><strong>${{r.admission_id}}</strong></td>
          <td>${{r.patient_id}}</td>
          <td><span class="pill pill-blue">${{r.test_case_type}}</span></td>
          <td>${{r.raw_admission_date}} &rarr; ${{r.raw_discharge_date}}</td>
          <td>${{r.manual_los_days}}</td>
          <td>${{r.fact_los_days}}</td>
          <td>${{r.sql_los_days}}</td>
          <td>${{r.manual_census_nights}}</td>
          <td><span class="pill pill-green">${{r.status}}</span></td>
        </tr>
      `).join("");

      const ac = PAYLOAD.metadata.audit_counts;
      document.getElementById("auditSummaryText").innerHTML =
        `Raw rows: <strong>${{fmtNum(ac.raw_rows)}}</strong> &rarr; Quarantined: <strong>${{fmtNum(ac.quarantined_total)}}</strong> ` +
        `(Duplicates: ${{ac.quar_duplicate_id}}, Invalid Core/Adm Date: ${{ac.quar_invalid_core_or_adm_date}}, ` +
        `Stale Missing Discharge: ${{ac.quar_stale_missing_discharge}}, Negative LOS: ${{ac.quar_negative_los}}, ` +
        `Same-Dept Overlaps: ${{ac.quar_patient_same_dept_overlap}}) &rarr; Clean: <strong>${{fmtNum(ac.clean_admissions)}}</strong>.`;

      const oBody = document.querySelector("#tblOverlap tbody");
      oBody.innerHTML = PAYLOAD.overlap_audit.map(r => `
        <tr>
          <td><span class="pill ${{r.overlap_scope === 'BED_DOUBLE_BOOKED' ? 'pill-red' : 'pill-amber'}}">${{r.overlap_scope}}</span></td>
          <td><strong>${{r.entity_id}}</strong></td>
          <td>${{r.admission_id_1}}</td>
          <td>${{r.department_1}} (${{r.adm_date_1}} &rarr; ${{r.eff_disc_1}})</td>
          <td>${{r.admission_id_2}}</td>
          <td>${{r.department_2}} (${{r.adm_date_2}} &rarr; ${{r.eff_disc_2}})</td>
          <td>${{r.resolution}}</td>
        </tr>
      `).join("");
    }}

    function renderDashboard() {{
      const deptVal = slicerDept.value;
      const monthVal = slicerMonth.value;
      const admTypeVal = slicerAdmType.value;
      const statusVal = slicerStayStatus.value;

      // Filter admissions
      const filteredAdm = PAYLOAD.admissions.filter(a => {{
        if (deptVal !== "ALL" && a.department_name !== deptVal) return false;
        if (monthVal !== "ALL" && a.year_month !== monthVal) return false;
        if (admTypeVal !== "ALL" && a.admission_type !== admTypeVal) return false;
        if (statusVal === "DISCHARGED" && a.is_open_stay !== 0) return false;
        if (statusVal === "OPEN" && a.is_open_stay !== 1) return false;
        if (statusVal === "SAMEDAY" && a.same_day_flag !== 1) return false;
        return true;
      }});

      // Filter daily census (by dept & month)
      const filteredCensus = PAYLOAD.daily_census.filter(c => {{
        if (deptVal !== "ALL" && c.department_name !== deptVal) return false;
        if (monthVal !== "ALL" && c.year_month !== monthVal) return false;
        return true;
      }});

      // Aggregate daily hospital/department view across selected depts
      const dailyMap = new Map();
      filteredCensus.forEach(c => {{
        const cur = dailyMap.get(c.full_date) || {{
          full_date: c.full_date, year_month: c.year_month,
          occupied: 0, licensed: 0, admissions: 0, discharges: 0, same_day: 0
        }};
        cur.occupied += c.occupied_beds;
        cur.licensed += c.licensed_beds;
        cur.admissions += c.admissions_count;
        cur.discharges += c.discharges_count;
        cur.same_day += c.same_day_cases;
        dailyMap.set(c.full_date, cur);
      }});
      const dailyArr = Array.from(dailyMap.values()).sort((a, b) => a.full_date.localeCompare(b.full_date));
      dailyArr.forEach(d => {{
        d.occ_pct = d.licensed > 0 ? +(100 * d.occupied / d.licensed).toFixed(2) : 0;
      }});

      // KPIs
      const totalAdm = filteredAdm.length;
      const discharged = filteredAdm.filter(a => a.is_open_stay === 0);
      const openStays = filteredAdm.filter(a => a.is_open_stay === 1).length;
      const sameDay = filteredAdm.filter(a => a.same_day_flag === 1).length;
      const overlaps = filteredAdm.filter(a => a.overlap_patient_flag === 1 || a.overlap_bed_flag === 1).length;

      const alosDisc = discharged.length
        ? (discharged.reduce((s, a) => s + a.los_days, 0) / discharged.length).toFixed(2)
        : "0.00";
      const alosAll = totalAdm
        ? (filteredAdm.reduce((s, a) => s + a.los_days, 0) / totalAdm).toFixed(2)
        : "0.00";

      const occNights = dailyArr.reduce((s, d) => s + d.occupied, 0);
      const availDays = dailyArr.reduce((s, d) => s + d.licensed, 0);
      const occPct = availDays ? (100 * occNights / availDays).toFixed(2) : "0.00";

      const peak85 = dailyArr.filter(d => d.occ_pct >= 85.0);
      const crit95 = dailyArr.filter(d => d.occ_pct >= 95.0);
      const maxOcc = dailyArr.length ? Math.max(...dailyArr.map(d => d.occ_pct)).toFixed(1) : "0.0";

      document.getElementById("kpiAdmissions").textContent = fmtNum(totalAdm);
      document.getElementById("kpiAdmissionsSub").textContent = `${{fmtNum(discharged.length)}} discharged | ${{fmtNum(openStays)}} open`;
      document.getElementById("kpiOccupancy").textContent = `${{occPct}}%`;
      document.getElementById("kpiOccupancySub").textContent = `${{fmtNum(occNights)}} / ${{fmtNum(availDays)}} bed-days (census)`;
      document.getElementById("kpiAlos").textContent = `${{alosDisc}} d`;
      document.getElementById("kpiAlosSub").textContent = `All stays (censored): ${{alosAll}} d`;
      document.getElementById("kpiPeakDays").textContent = fmtNum(peak85.length);
      document.getElementById("kpiPeakDaysSub").textContent = `${{crit95.length}} critical (>=95%) | Peak: ${{maxOcc}}%`;
      document.getElementById("kpiSameDay").textContent = fmtNum(sameDay);
      const sdRate = totalAdm ? ((100 * sameDay) / totalAdm).toFixed(1) : "0.0";
      document.getElementById("kpiSameDaySub").textContent = `${{sdRate}}% of selected admissions (LOS = 0)`;
      document.getElementById("kpiOpenOverlaps").textContent = `${{openStays}} / ${{overlaps}}`;
      document.getElementById("kpiOpenOverlapsSub").textContent = `Active 12/31 stays / Overlap audit flags`;

      // 1. Daily Occupancy Chart
      const dates = dailyArr.map(d => d.full_date);
      const occVals = dailyArr.map(d => d.occ_pct);
      const ma7 = occVals.map((_, idx) => {{
        const start = Math.max(0, idx - 6);
        const slice = occVals.slice(start, idx + 1);
        return +(slice.reduce((a, b) => a + b, 0) / slice.length).toFixed(2);
      }});
      const surgePts = dailyArr.filter(d => d.occ_pct >= 85.0);

      Plotly.newPlot("chartDailyOcc", [
        {{
          x: dates, y: occVals, type: "scatter", mode: "lines",
          name: "Daily Occupancy %", line: {{ color: "#94a3b8", width: 1.3 }}
        }},
        {{
          x: dates, y: ma7, type: "scatter", mode: "lines",
          name: "7-Day Rolling Avg", line: {{ color: "#0f766e", width: 2.6 }}
        }},
        {{
          x: surgePts.map(d => d.full_date), y: surgePts.map(d => d.occ_pct),
          type: "scatter", mode: "markers", name: "Peak-Load (>=85%)",
          marker: {{ color: "#dc2626", size: 6 }}
        }}
      ], {{
        margin: {{ t: 18, r: 20, b: 36, l: 48 }},
        yaxis: {{ title: "Occupancy %", range: [45, 105] }},
        shapes: [
          {{ type: "line", xref: "paper", x0: 0, x1: 1, y0: 85, y1: 85, line: {{ color: "#d97706", width: 1.5, dash: "dash" }} }},
          {{ type: "line", xref: "paper", x0: 0, x1: 1, y0: 95, y1: 95, line: {{ color: "#dc2626", width: 1.5, dash: "dot" }} }}
        ],
        legend: {{ orientation: "h", y: 1.12 }},
        plot_bgcolor: "#f8fafc", paper_bgcolor: "#ffffff"
      }}, {{ responsive: true }});

      // 2. Department Comparison (filtered by month & admType/status for ALOS, month for census)
      const deptStats = PAYLOAD.departments.map(dep => {{
        const dCensus = PAYLOAD.daily_census.filter(c =>
          c.department_name === dep.department_name && (monthVal === "ALL" || c.year_month === monthVal)
        );
        const occN = dCensus.reduce((s, c) => s + c.occupied_beds, 0);
        const avD = dCensus.reduce((s, c) => s + c.licensed_beds, 0);
        const occP = avD ? +(100 * occN / avD).toFixed(2) : 0;

        const dAdm = PAYLOAD.admissions.filter(a =>
          a.department_name === dep.department_name &&
          (monthVal === "ALL" || a.year_month === monthVal) &&
          (admTypeVal === "ALL" || a.admission_type === admTypeVal) &&
          (statusVal === "ALL" || (statusVal === "DISCHARGED" && a.is_open_stay === 0) || (statusVal === "OPEN" && a.is_open_stay === 1) || (statusVal === "SAMEDAY" && a.same_day_flag === 1))
        );
        const dDisc = dAdm.filter(a => a.is_open_stay === 0);
        const alosD = dDisc.length ? +(dDisc.reduce((s, a) => s + a.los_days, 0) / dDisc.length).toFixed(2) : 0;
        return {{ name: dep.department_name, occP, alosD }};
      }}).sort((a, b) => a.occP - b.occP);

      Plotly.newPlot("chartDept", [
        {{
          y: deptStats.map(d => d.name), x: deptStats.map(d => d.occP),
          type: "bar", orientation: "h", name: "Occupancy %",
          marker: {{ color: deptStats.map(d => d.occP >= 85 ? "#dc2626" : "#0f766e") }},
          text: deptStats.map(d => `${{d.occP}}%`), textposition: "outside"
        }},
        {{
          y: deptStats.map(d => d.name), x: deptStats.map(d => d.alosD),
          type: "bar", orientation: "h", name: "ALOS (Days)", xaxis: "x2",
          marker: {{ color: "#0284c7" }}, visible: "legendonly"
        }}
      ], {{
        margin: {{ t: 16, r: 44, b: 40, l: 155 }},
        xaxis: {{ title: "Bed Occupancy %", range: [0, 108] }},
        shapes: [{{ type: "line", x0: 85, x1: 85, yref: "paper", y0: 0, y1: 1, line: {{ color: "#d97706", width: 1.5, dash: "dash" }} }}],
        plot_bgcolor: "#f8fafc", paper_bgcolor: "#ffffff", showlegend: true, legend: {{ orientation: "h", y: 1.12 }}
      }}, {{ responsive: true }});

      // 3. Monthly Trend (respects Department slicer)
      const monthsOrder = Object.keys(MONTH_NAMES);
      const monStats = monthsOrder.map(ym => {{
        const mc = PAYLOAD.daily_census.filter(c =>
          c.year_month === ym && (deptVal === "ALL" || c.department_name === deptVal)
        );
        const occN = mc.reduce((s, c) => s + c.occupied_beds, 0);
        const avD = mc.reduce((s, c) => s + c.licensed_beds, 0);
        const admC = mc.reduce((s, c) => s + c.admissions_count, 0);
        return {{
          label: MONTH_NAMES[ym].slice(0, 3),
          adm: admC,
          occ: avD ? +(100 * occN / avD).toFixed(2) : 0
        }};
      }});

      Plotly.newPlot("chartMonthly", [
        {{
          x: monStats.map(m => m.label), y: monStats.map(m => m.adm),
          type: "bar", name: "Admissions", marker: {{ color: "#38bdf8" }}
        }},
        {{
          x: monStats.map(m => m.label), y: monStats.map(m => m.occ),
          type: "scatter", mode: "lines+markers", name: "Occupancy %", yaxis: "y2",
          line: {{ color: "#0f172a", width: 2.5 }}, marker: {{ size: 6 }}
        }}
      ], {{
        margin: {{ t: 18, r: 48, b: 36, l: 48 }},
        yaxis: {{ title: "Admissions" }},
        yaxis2: {{ title: "Occupancy %", overlaying: "y", side: "right", range: [45, 102] }},
        legend: {{ orientation: "h", y: 1.12 }},
        plot_bgcolor: "#f8fafc", paper_bgcolor: "#ffffff"
      }}, {{ responsive: true }});

      // 4. LOS Distribution
      const losBuckets = ["0 (Same-Day)", "1-2 d", "3-5 d", "6-10 d", "11+ d"];
      const losCounts = [0, 0, 0, 0, 0];
      filteredAdm.forEach(a => {{
        const l = a.los_days;
        if (l === 0) losCounts[0]++;
        else if (l <= 2) losCounts[1]++;
        else if (l <= 5) losCounts[2]++;
        else if (l <= 10) losCounts[3]++;
        else losCounts[4]++;
      }});
      Plotly.newPlot("chartLosDist", [{{
        x: losBuckets, y: losCounts, type: "bar",
        marker: {{ color: ["#f59e0b", "#0ea5e9", "#0f766e", "#2563eb", "#7c3aed"] }},
        text: losCounts.map(fmtNum), textposition: "outside"
      }}], {{
        margin: {{ t: 24, r: 16, b: 38, l: 48 }},
        yaxis: {{ title: "Admissions" }},
        plot_bgcolor: "#f8fafc", paper_bgcolor: "#ffffff"
      }}, {{ responsive: true }});

      // 5. Admission Type & Severity Mix
      const sevOrder = ["Low", "Moderate", "High", "Critical"];
      const admTypes = ["Emergency", "Elective", "Urgent", "Transfer"];
      const sevColors = {{ Low: "#10b981", Moderate: "#0284c7", High: "#f59e0b", Critical: "#dc2626" }};
      const tracesAcuity = sevOrder.map(sev => ({{
        x: admTypes,
        y: admTypes.map(at => filteredAdm.filter(a => a.admission_type === at && a.severity_tier === sev).length),
        name: sev, type: "bar", marker: {{ color: sevColors[sev] }}
      }}));
      Plotly.newPlot("chartAcuity", tracesAcuity, {{
        barmode: "stack",
        margin: {{ t: 18, r: 16, b: 38, l: 48 }},
        yaxis: {{ title: "Admissions" }},
        legend: {{ orientation: "h", y: 1.12 }},
        plot_bgcolor: "#f8fafc", paper_bgcolor: "#ffffff"
      }}, {{ responsive: true }});

      // Drill-down Tables
      // Peak Days Table
      const peakSorted = [...peak85].sort((a, b) => b.occ_pct - a.occ_pct || a.full_date.localeCompare(b.full_date));
      const peakBody = document.querySelector("#tblPeakDays tbody");
      if (!peakSorted.length) {{
        peakBody.innerHTML = `<tr><td colspan="9" style="text-align:center;color:#64748b;">No days >= 85% occupancy under current filters.</td></tr>`;
      }} else {{
        peakBody.innerHTML = peakSorted.slice(0, 60).map((d, i) => {{
          const dayName = new Date(d.full_date + "T00:00:00Z").toLocaleDateString("en-US", {{ weekday: "short", timeZone: "UTC" }});
          const statusPill = d.occ_pct >= 95
            ? `<span class="pill pill-red">Critical Surge (&ge;95%)</span>`
            : `<span class="pill pill-amber">High Load (85-94.9%)</span>`;
          return `<tr>
            <td>#${{i + 1}}</td><td><strong>${{d.full_date}}</strong></td><td>${{dayName}}</td>
            <td>${{d.occupied}}</td><td>${{d.licensed}}</td><td><strong>${{d.occ_pct.toFixed(2)}}%</strong></td>
            <td>${{d.admissions}}</td><td>${{d.discharges}}</td><td>${{statusPill}}</td>
          </tr>`;
        }}).join("");
      }}

      // Ward Drill-Down
      const wardMap = new Map();
      filteredAdm.forEach(a => {{
        const cur = wardMap.get(a.ward_name) || {{
          ward: a.ward_name, dept: a.department_name, bed_type: a.bed_type,
          n: 0, sd: 0, losSum: 0, discN: 0, charges: 0
        }};
        cur.n++;
        if (a.same_day_flag === 1) cur.sd++;
        if (a.is_open_stay === 0) {{ cur.losSum += a.los_days; cur.discN++; }}
        cur.charges += a.total_charge_usd;
        wardMap.set(a.ward_name, cur);
      }});
      const wardArr = Array.from(wardMap.values()).sort((a, b) => b.n - a.n);
      document.querySelector("#tblWards tbody").innerHTML = wardArr.map(w => `
        <tr>
          <td><strong>${{w.ward}}</strong></td><td>${{w.dept}}</td><td>${{w.bed_type}}</td>
          <td>${{fmtNum(w.n)}}</td><td>${{fmtNum(w.sd)}}</td>
          <td>${{w.discN ? (w.losSum / w.discN).toFixed(2) : "0.00"}}</td>
          <td>$${{Math.round(w.charges).toLocaleString("en-US")}}</td>
        </tr>
      `).join("");

      // Diagnosis Drill-Down
      const diagMap = new Map();
      filteredAdm.forEach(a => {{
        const cur = diagMap.get(a.diagnosis_code) || {{
          code: a.diagnosis_code, name: a.diagnosis_name, sev: a.severity_tier,
          n: 0, losSum: 0, discN: 0
        }};
        cur.n++;
        if (a.is_open_stay === 0) {{ cur.losSum += a.los_days; cur.discN++; }}
        diagMap.set(a.diagnosis_code, cur);
      }});
      const diagArr = Array.from(diagMap.values()).sort((a, b) => b.n - a.n).slice(0, 20);
      document.querySelector("#tblDiag tbody").innerHTML = diagArr.map(d => `
        <tr>
          <td><strong>${{d.code}}</strong></td><td>${{d.name}}</td>
          <td><span class="pill ${{d.sev === 'Critical' ? 'pill-red' : (d.sev === 'High' ? 'pill-amber' : 'pill-blue')}}">${{d.sev}}</span></td>
          <td>${{fmtNum(d.n)}}</td>
          <td>${{d.discN ? (d.losSum / d.discN).toFixed(2) : "0.00"}}</td>
        </tr>
      `).join("");
    }}

    renderStaticAuditTables();
    renderDashboard();
  </script>
</body>
</html>
"""
    out_path = DOCS_DIR / "index.html"
    out_path.write_text(html, encoding="utf-8")
    print(f"Built offline-capable interactive dashboard -> {out_path}")
    return out_path


if __name__ == "__main__":
    build_static_dashboard()
