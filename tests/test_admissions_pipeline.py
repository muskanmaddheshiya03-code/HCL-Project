"""Automated unit & integration tests for Project 14: Hospital Admissions & Bed Occupancy."""

from __future__ import annotations

import os
import sqlite3
import unittest
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib")

import pandas as pd

from src.admissions_pipeline import (
    BASE_DIR,
    clean_and_audit_admissions,
    parse_mixed_date,
)
from src.generate_data import build_bed_catalog
from src.verify_los_20_patients import verify_20_patients


class TestAdmissionsPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.processed = BASE_DIR / "data" / "processed"
        cls.fact_adm = pd.read_csv(cls.processed / "fact_admissions.csv")
        cls.fact_census = pd.read_csv(cls.processed / "fact_daily_bed_census.csv")
        cls.dim_dept = pd.read_csv(cls.processed / "dim_department.csv")
        cls.quar = pd.read_csv(BASE_DIR / "reports" / "quarantined_raw_rows.csv")
        cls.overlap = pd.read_csv(BASE_DIR / "reports" / "overlapping_stays_audit.csv")

    def test_mixed_date_parsing(self) -> None:
        self.assertEqual(parse_mixed_date("2025-03-15").isoformat(), "2025-03-15")
        self.assertEqual(parse_mixed_date("15/03/2025").isoformat(), "2025-03-15")
        self.assertEqual(parse_mixed_date("03-15-2025").isoformat(), "2025-03-15")
        self.assertEqual(parse_mixed_date("2025/03/15 14:30:00").isoformat(), "2025-03-15")
        self.assertIsNone(parse_mixed_date("2025-13-45"))
        self.assertIsNone(parse_mixed_date("N/A"))
        self.assertIsNone(parse_mixed_date(""))

    def test_same_day_discharges_handled(self) -> None:
        sd = self.fact_adm[self.fact_adm["same_day_flag"] == 1]
        self.assertGreater(len(sd), 100)
        self.assertTrue((sd["los_days"] == 0).all())
        self.assertTrue((sd["census_nights_2025"] == 0).all())
        self.assertTrue((sd["admission_date"] == sd["discharge_date"]).all())

    def test_missing_discharge_dates_split_cleanly(self) -> None:
        open_stays = self.fact_adm[self.fact_adm["is_open_stay"] == 1]
        self.assertGreater(len(open_stays), 10)
        self.assertTrue((open_stays["discharge_status"] == "Admitted").all())
        self.assertTrue((open_stays["effective_discharge_date"] == "2025-12-31").all())
        self.assertTrue((open_stays["census_end_exclusive"] == "2026-01-01").all())
        self.assertIn("QUAR_STALE_MISSING_DISCHARGE_DATE", set(self.quar["quarantine_reason"]))

    def test_negative_los_and_duplicates_quarantined(self) -> None:
        reasons = set(self.quar["quarantine_reason"])
        self.assertIn("QUAR_NEGATIVE_LOS", reasons)
        self.assertIn("QUAR_DUPLICATE_ADMISSION_ID", reasons)
        self.assertTrue((self.fact_adm["los_days"] >= 0).all())

    def test_overlapping_stays_synthetic_unit_case(self) -> None:
        dept_df, bed_df = build_bed_catalog()
        test_rows = pd.DataFrame(
            [
                # Same patient, same dept overlap -> second row quarantined
                {
                    "admission_id": "T-1", "patient_id": "P-1", "patient_age": 40,
                    "patient_gender": "Male", "insurance_type": "Private",
                    "department_name": "Cardiology", "ward_name": "CARD-Ward",
                    "bed_id": "CARD-B001", "admission_date": "2025-05-01",
                    "discharge_date": "2025-05-06", "admission_type": "Urgent",
                    "discharge_status": "Discharged", "diagnosis_code": "I10",
                    "diagnosis_name": "Hypertensive Crisis", "icd_category": "Cardiovascular",
                    "severity_tier": "Moderate", "total_charge_usd": 5000.0,
                },
                {
                    "admission_id": "T-2", "patient_id": "P-1", "patient_age": 40,
                    "patient_gender": "Male", "insurance_type": "Private",
                    "department_name": "Cardiology", "ward_name": "CARD-Ward",
                    "bed_id": "CARD-B002", "admission_date": "2025-05-03",
                    "discharge_date": "2025-05-08", "admission_type": "Urgent",
                    "discharge_status": "Discharged", "diagnosis_code": "I10",
                    "diagnosis_name": "Hypertensive Crisis", "icd_category": "Cardiovascular",
                    "severity_tier": "Moderate", "total_charge_usd": 5000.0,
                },
                # Different patients sharing same bed on overlapping dates -> flagged
                {
                    "admission_id": "T-3", "patient_id": "P-2", "patient_age": 55,
                    "patient_gender": "Female", "insurance_type": "Medicare",
                    "department_name": "Orthopedics", "ward_name": "ORTH-Ward-1",
                    "bed_id": "ORTH-B001", "admission_date": "2025-06-10",
                    "discharge_date": "2025-06-15", "admission_type": "Elective",
                    "discharge_status": "Discharged", "diagnosis_code": "M17.1",
                    "diagnosis_name": "Knee OA", "icd_category": "Musculoskeletal",
                    "severity_tier": "Moderate", "total_charge_usd": 4000.0,
                },
                {
                    "admission_id": "T-4", "patient_id": "P-3", "patient_age": 60,
                    "patient_gender": "Male", "insurance_type": "Private",
                    "department_name": "Orthopedics", "ward_name": "ORTH-Ward-1",
                    "bed_id": "ORTH-B001", "admission_date": "2025-06-12",
                    "discharge_date": "2025-06-16", "admission_type": "Elective",
                    "discharge_status": "Discharged", "diagnosis_code": "M16.1",
                    "diagnosis_name": "Hip OA", "icd_category": "Musculoskeletal",
                    "severity_tier": "Moderate", "total_charge_usd": 4000.0,
                },
            ]
        )
        clean, quar, ov_audit, _ = clean_and_audit_admissions(test_rows, dept_df, bed_df)
        self.assertEqual(set(clean["admission_id"]), {"T-1", "T-3", "T-4"})
        self.assertEqual(list(quar["admission_id"]), ["T-2"])
        self.assertTrue((clean.loc[clean["admission_id"].isin(["T-3", "T-4"]), "overlap_bed_flag"] == 1).all())
        self.assertIn("BED_DOUBLE_BOOKED", set(ov_audit["overlap_scope"]))

    def test_census_and_sqlite_reconciliation(self) -> None:
        self.assertEqual(
            int(self.fact_census["occupied_beds"].sum()),
            int(self.fact_adm["census_nights_2025"].sum()),
        )
        self.assertEqual(
            int(self.fact_census["admissions_count"].sum()),
            int(len(self.fact_adm)),
        )
        self.assertEqual(
            int(self.fact_census["same_day_cases"].sum()),
            int(self.fact_adm["same_day_flag"].sum()),
        )

        conn = sqlite3.connect(self.processed / "hospital_occupancy.db")
        try:
            sql_nights = conn.execute(
                "SELECT SUM(total_occupied_beds) FROM vw_hospital_daily_occupancy"
            ).fetchone()[0]
            sql_peak_days = conn.execute(
                "SELECT COUNT(*) FROM vw_hospital_daily_occupancy WHERE occupancy_pct >= 85.0"
            ).fetchone()[0]
        finally:
            conn.close()

        self.assertEqual(int(sql_nights), int(self.fact_adm["census_nights_2025"].sum()))
        self.assertGreater(int(sql_peak_days), 10)

    def test_20_patient_scalar_verification(self) -> None:
        rows = verify_20_patients()
        self.assertEqual(len(rows), 20)
        self.assertTrue(all(r["status"] == "MATCH" for r in rows))


if __name__ == "__main__":
    unittest.main()
