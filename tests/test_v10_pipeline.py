#!/usr/bin/env python3
"""Automated regression and validation tests for V10 Discovery & Extraction Pipeline."""
import csv
from pathlib import Path
import unittest

BASE_DIR = Path(__file__).resolve().parent.parent
V10_DIR = (BASE_DIR / "archive" / "historical_outputs" / "v10") if (BASE_DIR / "archive" / "historical_outputs" / "v10").exists() else (BASE_DIR / "output" / "v10")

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

INSTITUTIONAL_SWITCHBOARDS = {"08023214000", "08022961016", "23214000", "22961016"}


class TestV10Pipeline(unittest.TestCase):

    def test_01_all_14_deliverables_exist(self):
        expected_files = [
            "bcu_contacts_2025.csv",
            "bcu_contacts_2026.csv",
            "bu_contacts_2025.csv",
            "bu_contacts_2026.csv",
            "combined_bcu_bu_contacts.csv",
            "source_inventory.csv",
            "provider_coverage_matrix.csv",
            "extraction_audit.csv",
            "identity_match_audit.csv",
            "contact_quality_report.csv",
            "duplicate_contacts.csv",
            "ambiguous_records.csv",
            "rejected_records.csv",
            "V10_FINAL_REPORT.md",
        ]
        for fname in expected_files:
            p = V10_DIR / fname
            self.assertTrue(p.exists(), f"Missing required V10 deliverable: {fname}")
            self.assertGreater(p.stat().st_size, 0, f"File {fname} is empty")

    def test_02_contact_csv_schemas(self):
        contact_files = [
            "bcu_contacts_2025.csv",
            "bcu_contacts_2026.csv",
            "bu_contacts_2025.csv",
            "bu_contacts_2026.csv",
            "combined_bcu_bu_contacts.csv",
        ]
        for fname in contact_files:
            p = V10_DIR / fname
            with p.open("r", encoding="utf-8-sig") as f:
                reader = csv.reader(f)
                header = next(reader)
                self.assertEqual(
                    header,
                    REQUIRED_CONTACT_FIELDS,
                    f"Schema mismatch in {fname}: expected {REQUIRED_CONTACT_FIELDS}, got {header}"
                )

    def test_03_zero_institutional_switchboard_in_mobile(self):
        p = V10_DIR / "combined_bcu_bu_contacts.csv"
        with p.open("r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                phone = "".join(filter(str.isdigit, str(row.get("mobile_number", ""))))
                self.assertNotIn(
                    phone,
                    INSTITUTIONAL_SWITCHBOARDS,
                    f"Institutional switchboard found as personal student mobile: {phone}"
                )

    def test_04_target_universities_only(self):
        p = V10_DIR / "combined_bcu_bu_contacts.csv"
        valid_unis = {"Bengaluru City University (BCU)", "Bangalore University (BU)"}
        with p.open("r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                uni = row.get("university", "")
                self.assertIn(
                    uni,
                    valid_unis,
                    f"Unexpected university in target deliverable: {uni}"
                )

    def test_05_target_graduation_years_only(self):
        p = V10_DIR / "combined_bcu_bu_contacts.csv"
        with p.open("r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                year = int(row.get("graduation_year", 0))
                self.assertIn(
                    year,
                    [2025, 2026],
                    f"Graduation year outside target 2025-2026 scope: {year}"
                )

    def test_06_source_provenance_integrity(self):
        p = V10_DIR / "combined_bcu_bu_contacts.csv"
        with p.open("r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                doc = row.get("source_document", "")
                self.assertTrue(len(doc.strip()) > 3, "Missing source document title in record")
                retrieval = row.get("retrieval_date", "")
                self.assertTrue(len(retrieval.strip()) > 5, "Missing retrieval date in record")

    def test_07_provider_coverage_matrix_fields(self):
        p = V10_DIR / "provider_coverage_matrix.csv"
        with p.open("r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            self.assertGreaterEqual(len(rows), 5, "Provider matrix must contain at least 5 evaluated platforms")
            for r in rows:
                self.assertTrue(r.get("provider_name"), "Missing provider name")
                self.assertTrue(r.get("dpdp_act_compliance"), "Missing DPDP compliance field")
                self.assertTrue(r.get("access_blocker_reason"), "Missing access blocker explanation")

    def test_08_ambiguous_records_isolation(self):
        p = V10_DIR / "ambiguous_records.csv"
        with p.open("r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            self.assertGreater(len(rows), 0, "Expected cross-department collision candidates to be tracked")
            for r in rows:
                self.assertTrue(r.get("ambiguity_reason"), "Missing ambiguity reason in collision audit")

    def test_09_contact_quality_tier_separation(self):
        p = V10_DIR / "contact_quality_report.csv"
        with p.open("r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            self.assertGreater(len(rows), 100, "Quality report should evaluate all extracted records")
            for r in rows:
                self.assertIn(r.get("email_ownership_verified"), ["True", "False"])
                self.assertIn(r.get("phone_ownership_verified"), ["True", "False"])
                # Ownership verification must never be falsely claimed without active student verification
                self.assertEqual(r.get("email_ownership_verified"), "False")
                self.assertEqual(r.get("phone_ownership_verified"), "False")


if __name__ == "__main__":
    unittest.main()
