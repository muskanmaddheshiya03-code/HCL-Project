# 20-Patient Manual Length-of-Stay (LOS) Verification Report

This audit independently recomputes Length of Stay (`los_days`), Same-Day Discharge flags, Open-Stay censoring (`2025-12-31`), and 2025 Midnight Census Nights for **20 stratified sample admissions** directly from raw CSV date strings using pure Python `datetime` scalar logic (zero `pandas` dependency), and reconciles against both `fact_admissions.csv` and SQLite `julianday()` SQL arithmetic.

**Result:** **20 / 20 admissions matched (100.0% parity across Raw Scalar Python, Processed Fact Table, and SQLite SQL).**

| Admission ID | Patient ID | Test Case | Raw Dates (Adm -> Disc) | Manual LOS | Fact LOS | SQL LOS | 2025 Census Nights | Verification |
|---|---|---|---|---:|---:|---:|---:|---|
| ADM-000048 | PAT-00626 | Same-Day Discharge | `2025-01-01` -> `2025-01-01` | 0 | 0 | 0 | 0 | **MATCH** |
| ADM-000129 | PAT-03709 | Same-Day Discharge | `2025-01-01` -> `2025-01-01` | 0 | 0 | 0 | 0 | **MATCH** |
| ADM-000130 | PAT-04114 | Same-Day Discharge | `2025-01-01` -> `2025-01-01` | 0 | 0 | 0 | 0 | **MATCH** |
| ADM-000131 | PAT-03462 | Same-Day Discharge | `2025-01-01` -> `2025-01-01` | 0 | 0 | 0 | 0 | **MATCH** |
| ADM-013886 | PAT-03198 | Active Open Stay | `2025-12-08` -> `<NULL - Admitted>` | 23 | 23 | 23 | 24 | **MATCH** |
| ADM-014165 | PAT-03493 | Active Open Stay | `2025-12-13` -> `<NULL - Admitted>` | 18 | 18 | 18 | 19 | **MATCH** |
| ADM-014210 | PAT-01527 | Active Open Stay | `2025-12-15` -> `<NULL - Admitted>` | 16 | 16 | 16 | 17 | **MATCH** |
| ADM-014267 | PAT-02012 | Active Open Stay | `2025-12-16` -> `<NULL - Admitted>` | 15 | 15 | 15 | 16 | **MATCH** |
| ADM-014992 | PAT-90301 | Patient Overlap (Transfer) | `2025-06-12` -> `2025-06-15` | 3 | 3 | 3 | 3 | **MATCH** |
| ADM-014993 | PAT-90301 | Patient Overlap (Transfer) | `2025-06-14` -> `2025-06-19` | 5 | 5 | 5 | 5 | **MATCH** |
| ADM-014994 | PAT-90302 | Patient Overlap (Transfer) | `2025-07-12` -> `2025-07-15` | 3 | 3 | 3 | 3 | **MATCH** |
| ADM-004362 | PAT-00457 | Bed Overlap (Audit) | `2025-04-10` -> `2025-04-15` | 5 | 5 | 5 | 5 | **MATCH** |
| ADM-014986 | PAT-90201 | Bed Overlap (Audit) | `2025-04-10` -> `2025-04-15` | 5 | 5 | 5 | 5 | **MATCH** |
| ADM-005408 | PAT-03244 | Bed Overlap (Audit) | `2025-05-09` -> `2025-05-11` | 2 | 2 | 2 | 2 | **MATCH** |
| ADM-000225 | PAT-03351 | Long Stay (>=10d) | `2025-01-03` -> `2025-01-31` | 28 | 28 | 28 | 28 | **MATCH** |
| ADM-000682 | PAT-01753 | Long Stay (>=10d) | `2025-01-12` -> `2025-02-09` | 28 | 28 | 28 | 28 | **MATCH** |
| ADM-000917 | PAT-00483 | Long Stay (>=10d) | `2025-01-17` -> `2025-02-14` | 28 | 28 | 28 | 28 | **MATCH** |
| ADM-000001 | PAT-01558 | Standard Stay | `2025-01-01` -> `01-07-2025` | 6 | 6 | 6 | 6 | **MATCH** |
| ADM-000002 | PAT-00347 | Standard Stay | `2025-01-01` -> `2025-01-02` | 1 | 1 | 1 | 1 | **MATCH** |
| ADM-000003 | PAT-02895 | Standard Stay | `2025-01-01` -> `01-02-2025` | 1 | 1 | 1 | 1 | **MATCH** |
