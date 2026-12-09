# Executive Insights Summary: Hospital Admissions & Bed Occupancy (2025)

## 1. Headline Operational KPIs

- **Validated Admissions:** **14,994** (`14,819` discharged, `175` active inpatients on `2025-12-31`, `2,206` same-day discharges)
- **Overall Bed Occupancy Rate:** **75.15%** (`54,863` occupied bed-nights out of `73,000` available bed-days across `200` licensed beds)
- **Average Length of Stay (ALOS):** **3.65 days** (discharged stays) | **3.65 days** (all stays incl. censored active)
- **Peak-Load & Surge Exposure:** **69 days** exceeded the **85% safe capacity threshold**, including **29 critical surge days (>=95%)** (peak single-day load: **99.50%** on `2025-01-13`).

## 2. Department Performance Breakdown

| Department | Licensed Beds | Admissions | Same-Day Discharges | ALOS (Discharged) | Annual Occupancy % |
|---|---:|---:|---:|---:|---:|
| Emergency & Trauma | 30 | 3,866 | 983 | 2.20 d | 77.78% |
| ICU / Critical Care | 20 | 868 | 28 | 6.49 d | 77.37% |
| General Medicine | 55 | 3,474 | 326 | 4.36 d | 75.61% |
| Pediatrics & Maternity | 30 | 2,734 | 321 | 3.03 d | 75.46% |
| Orthopedics | 30 | 1,982 | 231 | 4.07 d | 73.74% |
| Cardiology | 35 | 2,070 | 317 | 4.43 d | 71.87% |

### Key Departmental Findings
1. **Highest Utilization Pressure:** **Emergency & Trauma** ran at **77.78%** annual occupancy with an ALOS of **2.20 days**, leaving minimal surge buffer during winter peaks.
2. **Capacity Headroom:** **Cardiology** averaged **71.87%** occupancy (`4.43` day ALOS), making it a candidate for flexible swing-bed allocation during winter respiratory surges.
3. **Same-Day Observation Buffer:** Emergency & Trauma handled high same-day turnover (`983` same-day discharges), preventing unnecessary overnight admissions.

## 3. Seasonality & Top 10 Peak-Load Days

- **Peak Month:** **Dec (2025-12)** at **91.85%** occupancy (`1,443` admissions).
- **Lowest Month:** **May (2025-05)** at **65.10%** occupancy (`1,109` admissions).

| Rank | Date | Occupied / Licensed Beds | Occupancy % | Admissions | Discharges |
|---|---|---:|---:|---:|---:|
| #1 | 2025-01-13 (Mon) | 199 / 200 | 99.50% | 82 | 41 |
| #1 | 2025-01-14 (Tue) | 199 / 200 | 99.50% | 45 | 45 |
| #1 | 2025-01-15 (Wed) | 199 / 200 | 99.50% | 56 | 56 |
| #1 | 2025-01-16 (Thu) | 199 / 200 | 99.50% | 43 | 43 |
| #1 | 2025-01-17 (Fri) | 199 / 200 | 99.50% | 56 | 56 |
| #1 | 2025-01-20 (Mon) | 199 / 200 | 99.50% | 68 | 55 |
| #1 | 2025-01-21 (Tue) | 199 / 200 | 99.50% | 29 | 29 |
| #1 | 2025-01-22 (Wed) | 199 / 200 | 99.50% | 61 | 61 |
| #1 | 2025-01-23 (Thu) | 199 / 200 | 99.50% | 42 | 42 |
| #1 | 2025-01-24 (Fri) | 199 / 200 | 99.50% | 47 | 47 |

## 4. Operational Recommendations

1. **Dynamic Winter Surge Staffing (Nov–Feb):** Pre-schedule float nursing capacity and expand discharge-lounge hours during mid-January, mid-November, and mid-December surge windows when hospital occupancy breaches 90–95%.
2. **Bed-Board Overlap Governance:** Enforce real-time EHR bed-release validation to eliminate the **25** double-booked bed-stay flags identified in `overlapping_stays_audit.csv`.
3. **Morning Discharge Huddles:** Shifting average discharge time earlier by 3–4 hours in `General Medicine` and `Cardiology` absorbs ED boarding bottlenecks before afternoon peak arrivals.
