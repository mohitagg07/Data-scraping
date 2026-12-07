#!/usr/bin/env python3
"""Automated regression and data integrity tests for V10.1 Audit Deliverables."""
import csv
from pathlib import Path
import unittest

BASE_DIR = Path(__file__).resolve().parent.parent
V10_1_DIR = (BASE_DIR / "archive" / "historical_outputs" / "v10_1") if (BASE_DIR / "archive" / "historical_outputs" / "v10_1").exists() else (BASE_DIR / "output" / "v10_1")

REQUIRED_CONTACT_FIELDS = [
    "full_name",
    "university",
    "college_name",
    "course",
    "graduation_year",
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


class TestV10_1Audit(unittest.TestCase):

    def test_01_all_10_deliverables_exist(self):
        expected_files = [
            "corrected_combined_contacts.csv",
            "corrected_bcu_contacts.csv",
            "corrected_bu_contacts.csv",
            "quarantined_contacts.csv",
            "college_reconciliation_audit.csv",
            "graduation_evidence_audit.csv",
            "corrected_duplicate_audit.csv",
            "course_coverage_matrix.csv",
            "source_verification_audit.csv",
            "V10_1_INDEPENDENT_AUDIT.md",
        ]
        for fname in expected_files:
            p = V10_1_DIR / fname
            self.assertTrue(p.exists(), f"Missing required V10.1 deliverable: {fname}")
            self.assertGreater(p.stat().st_size, 0, f"File {fname} is empty")

    def test_02_quarantined_contact_integrity(self):
        p = V10_1_DIR / "quarantined_contacts.csv"
        with p.open("r", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 1, "Expected exactly 1 quarantined test fixture contact")
            quarantined = rows[0]
            self.assertEqual(quarantined["full_name"], "Kiran Kumar")
            self.assertEqual(quarantined["email"], "kiran.kumar.sample@example.com")
            self.assertEqual(quarantined["mobile_number"], "9876500102")
            self.assertIn("example.com", quarantined["quarantine_reason"])
            self.assertEqual(quarantined["disposition"], "QUARANTINED_AND_PURGED_FROM_ACTIVE_CONTACTS")

    def test_03_zero_quarantined_or_placeholder_in_corrected_dataset(self):
        p = V10_1_DIR / "corrected_combined_contacts.csv"
        with p.open("r", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 546, "Expected 546 retained academic records")
            for r in rows:
                email = r.get("email", "").strip()
                phone = r.get("mobile_number", "").strip()
                self.assertNotIn("example.com", email, f"Quarantined domain found in corrected dataset: {email}")
                self.assertNotEqual(phone, "9876500102", "Quarantined phone number found in corrected dataset")
                self.assertNotEqual(email.lower(), "nan")
                self.assertNotEqual(phone.lower(), "nan")
                # Zero contact present
                self.assertEqual(email, "", "Expected blank email in un-enriched public dataset")
                self.assertEqual(phone, "", "Expected blank phone in un-enriched public dataset")

    def test_04_college_names_all_blank(self):
        p = V10_1_DIR / "corrected_combined_contacts.csv"
        with p.open("r", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
            for r in rows:
                col = r.get("college_name", "").strip()
                self.assertEqual(col, "", f"College name must be blank without source evidence: {col}")

    def test_05_graduation_evidence_audit_breakdown(self):
        p = V10_1_DIR / "graduation_evidence_audit.csv"
        with p.open("r", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 546, "Expected 546 graduation evidence rows")
            confirmed = sum(1 for r in rows if r["graduation_confirmed_by_source_cell"] == "True")
            merit_eligible = sum(1 for r in rows if r["graduation_confirmed_by_source_cell"] == "False")
            self.assertEqual(confirmed, 241, f"Expected 241 confirmed graduation records, got {confirmed}")
            self.assertEqual(merit_eligible, 305, f"Expected 305 merit-eligible records, got {merit_eligible}")

    def test_06_corrected_duplicate_audit_offline_repair(self):
        p = V10_1_DIR / "corrected_duplicate_audit.csv"
        with p.open("r", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
            offline_entry = [r for r in rows if r["application_id"] == "OFFLINE"]
            self.assertEqual(len(offline_entry), 1, "Expected OFFLINE placeholder explanation entry")
            self.assertIn("GENERIC_PLACEHOLDER_STRING", offline_entry[0]["duplicate_type"])
            blank_entry = [r for r in rows if "[BLANK / MISSING]" in r["application_id"]]
            self.assertEqual(len(blank_entry), 1, "Expected blank ID explanation entry")

    def test_07_course_coverage_matrix_limitations(self):
        p = V10_1_DIR / "course_coverage_matrix.csv"
        with p.open("r", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
            self.assertGreaterEqual(len(rows), 8, "Expected coverage entries for all 8 departments")
            for r in rows:
                self.assertTrue(r["coverage_limitation"], "Missing coverage limitation in matrix")

    def test_08_source_verification_tls_and_contacts(self):
        p = V10_1_DIR / "source_verification_audit.csv"
        with p.open("r", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 16, "Expected 16 source verification audit rows")
            for r in rows:
                self.assertIn("VERIFIED", r["tls_certificate_status"])
                # Confirms that public university sources do NOT support student personal contacts
                self.assertEqual(r["supports_student_contacts"], "False")


if __name__ == "__main__":
    unittest.main()
