#!/usr/bin/env python3
"""Automated regression and cross-file reconciliation tests for V10.2 Audit Deliverables."""
import csv
from pathlib import Path
import unittest

BASE_DIR = Path(__file__).resolve().parent.parent
V10_2_DIR = (BASE_DIR / "archive" / "historical_outputs" / "v10_2") if (BASE_DIR / "archive" / "historical_outputs" / "v10_2").exists() else (BASE_DIR / "output" / "v10_2")

REQUIRED_ACADEMIC_FIELDS = [
    "full_name",
    "university",
    "college_name",
    "course",
    "graduation_year",
    "graduation_year_status",
    "graduation_confirmed_by_source",
    "email",
    "mobile_number",
    "email_source_url",
    "phone_source_url",
    "source_document",
    "source_page",
    "retrieval_date",
    "identity_confidence",
    "email_confidence",
    "phone_confidence",
    "permission_status",
    "record_status",
]


class TestV10_2Audit(unittest.TestCase):

    def test_01_all_9_deliverables_exist(self):
        expected_files = [
            "final_combined_academic_records.csv",
            "bcu_academic_records.csv",
            "bu_academic_records.csv",
            "corrected_graduation_evidence.csv",
            "reconciled_course_coverage.csv",
            "identity_collision_review.csv",
            "contact_integrity_report.csv",
            "source_limitations_report.csv",
            "V10_2_FINAL_AUDIT.md",
        ]
        for fname in expected_files:
            p = V10_2_DIR / fname
            self.assertTrue(p.exists(), f"Missing required V10.2 deliverable: {fname}")
            self.assertGreater(p.stat().st_size, 0, f"File {fname} is empty")

    def test_02_graduation_year_misclassification_fix(self):
        p = V10_2_DIR / "final_combined_academic_records.csv"
        with p.open("r", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 546, "Expected exactly 546 academic records")

            c_2025 = [r for r in rows if r["graduation_year_status"] == "CONFIRMED_2025"]
            c_2026 = [r for r in rows if r["graduation_year_status"] == "CONFIRMED_2026"]
            unconf = [r for r in rows if r["graduation_year_status"] == "MERIT_ELIGIBLE_YEAR_UNCONFIRMED"]

            self.assertEqual(len(c_2025), 14, "Expected exactly 14 confirmed 2025 graduates")
            self.assertEqual(len(c_2026), 227, "Expected exactly 227 confirmed 2026 graduates")
            self.assertEqual(len(unconf), 305, "Expected exactly 305 merit-eligible unconfirmed records")

            # Check field assertions
            for r in c_2025:
                self.assertEqual(r["graduation_year"], "2025")
                self.assertEqual(r["graduation_confirmed_by_source"], "True")

            for r in c_2026:
                self.assertEqual(r["graduation_year"], "2026")
                self.assertEqual(r["graduation_confirmed_by_source"], "True")

            for r in unconf:
                # Crucial check: graduation_year must be BLANK if not explicitly supported!
                self.assertEqual(r["graduation_year"], "", "Unconfirmed records must have blank graduation_year")
                self.assertEqual(r["graduation_confirmed_by_source"], "False")

    def test_03_university_academic_record_counts(self):
        p_bcu = V10_2_DIR / "bcu_academic_records.csv"
        p_bu = V10_2_DIR / "bu_academic_records.csv"

        with p_bcu.open("r", encoding="utf-8-sig") as f:
            bcu_rows = list(csv.DictReader(f))
            self.assertEqual(len(bcu_rows), 73, "Expected 73 BCU records")
            for r in bcu_rows:
                self.assertEqual(r["university"], "Bengaluru City University (BCU)")
                self.assertEqual(r["college_name"], "")

        with p_bu.open("r", encoding="utf-8-sig") as f:
            bu_rows = list(csv.DictReader(f))
            self.assertEqual(len(bu_rows), 473, "Expected 473 BU records")
            for r in bu_rows:
                self.assertEqual(r["university"], "Bangalore University (BU)")
                self.assertEqual(r["college_name"], "")

        self.assertEqual(len(bcu_rows) + len(bu_rows), 546)

    def test_04_reconciled_course_coverage_matrix(self):
        p = V10_2_DIR / "reconciled_course_coverage.csv"
        with p.open("r", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 9, "Expected 9 course coverage rows")

            total_raw = sum(int(r["raw_source_rows"]) for r in rows)
            total_filtered = sum(int(r["filtered_rows"]) for r in rows)
            total_unique = sum(int(r["unique_candidates"]) for r in rows)
            total_overlaps = sum(int(r["duplicate_or_overlap_rows"]) for r in rows)
            total_rejected = sum(int(r["rejected_records"]) for r in rows)
            total_2025 = sum(int(r["confirmed_2025_count"]) for r in rows)
            total_2026 = sum(int(r["confirmed_2026_count"]) for r in rows)
            total_unconf = sum(int(r["unconfirmed_merit_eligible_count"]) for r in rows)

            self.assertEqual(total_filtered, 546, "Filtered rows sum must equal 546")
            self.assertEqual(total_unique, 540, "Unique candidates sum must equal 540")
            self.assertEqual(total_overlaps, 6, "Multi-program / duplicate overlaps sum must equal 6")
            self.assertEqual(total_raw, 1219, "Raw source rows sum must equal 1,219")
            self.assertEqual(total_2025, 14, "Confirmed 2025 sum must equal 14")
            self.assertEqual(total_2026, 227, "Confirmed 2026 sum must equal 227")
            self.assertEqual(total_unconf, 305, "Unconfirmed sum must equal 305")

            # Check BCU vs BU in matrix
            bcu_filtered = sum(int(r["filtered_rows"]) for r in rows if "BCU" in r["university"])
            bu_filtered = sum(int(r["filtered_rows"]) for r in rows if "BU" in r["university"])
            self.assertEqual(bcu_filtered, 73, "BCU filtered rows in coverage matrix must equal 73")
            self.assertEqual(bu_filtered, 473, "BU filtered rows in coverage matrix must equal 473")

    def test_05_identity_collision_review(self):
        p = V10_2_DIR / "identity_collision_review.csv"
        with p.open("r", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 8, "Expected 8 repeated identity pairs")

            same_person = [r for r in rows if r["classification"] == "confirmed_same_person_multiple_application"]
            distinct_person = [r for r in rows if r["classification"] == "distinct_person_same_name"]
            unresolved = [r for r in rows if r["classification"] == "unresolved_identity_collision"]

            self.assertEqual(len(same_person), 4, "Expected 4 confirmed multiple application pairs")
            self.assertEqual(len(distinct_person), 3, "Expected 3 distinct person pairs")
            self.assertEqual(len(unresolved), 1, "Expected 1 unresolved identity collision pair")

            # Ensure all verdict entries say DO_NOT_MERGE
            for r in rows:
                self.assertIn("DO_NOT_MERGE", r["merging_verdict"])

    def test_06_contact_integrity_zero_contacts(self):
        p = V10_2_DIR / "final_combined_academic_records.csv"
        with p.open("r", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
            for r in rows:
                email = r["email"].strip()
                phone = r["mobile_number"].strip()
                self.assertEqual(email, "", "Email must be blank in un-consented public dataset")
                self.assertEqual(phone, "", "Mobile number must be blank in un-consented public dataset")
                self.assertNotIn("example.com", email)
                self.assertNotIn("example.org", email)
                self.assertNotIn("example.net", email)
                self.assertFalse(phone.startswith("9876500"))
                for k, v in r.items():
                    self.assertNotEqual(v.lower(), "nan")
                    self.assertNotEqual(v.lower(), "null")

    def test_07_kiran_kumar_academic_record(self):
        p = V10_2_DIR / "final_combined_academic_records.csv"
        with p.open("r", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
            kiran_records = [r for r in rows if r["full_name"] == "Kiran Kumar"]
            self.assertEqual(len(kiran_records), 1, "Expected exactly 1 Kiran Kumar academic record")
            k = kiran_records[0]
            self.assertEqual(k["university"], "Bangalore University (BU)")
            self.assertEqual(k["course"], "Bachelor of Arts (B.A. Economics)")
            self.assertEqual(k["email"], "", "Kiran Kumar email must be blank")
            self.assertEqual(k["mobile_number"], "", "Kiran Kumar phone must be blank")
            self.assertNotEqual(k["email"], "kiran.kumar.sample@example.com")
            self.assertNotEqual(k["mobile_number"], "9876500102")

    def test_08_evidence_based_language_compliance(self):
        p = V10_2_DIR / "source_limitations_report.csv"
        with p.open("r", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 16, "Expected 16 source audit rows")
            for r in rows:
                self.assertEqual(
                    r["personal_contact_availability"],
                    "The inspected public university documents do not publish student personal phone numbers or email addresses."
                )


if __name__ == "__main__":
    unittest.main()
