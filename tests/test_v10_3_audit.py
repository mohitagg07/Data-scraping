#!/usr/bin/env python3
"""Automated regression and data integrity tests for V10.3 Contact Enrichment & Identity Engine."""
import csv
from pathlib import Path
import unittest

from v10_3_engine.consent_manager import ConsentManager
from v10_3_engine.contact_deduplication import ContactDeduplicator
from v10_3_engine.contact_discovery import ContactDiscoveryEngine
from v10_3_engine.contact_verification import ContactVerifier
from v10_3_engine.identity_resolver import IdentityResolver

BASE_DIR = Path(__file__).resolve().parent.parent
V10_2_DIR = (BASE_DIR / "archive" / "historical_outputs" / "v10_2") if (BASE_DIR / "archive" / "historical_outputs" / "v10_2").exists() else (BASE_DIR / "output" / "v10_2")
V10_3_DIR = (BASE_DIR / "archive" / "historical_outputs" / "v10_3") if (BASE_DIR / "archive" / "historical_outputs" / "v10_3").exists() else (BASE_DIR / "output" / "v10_3")

EXPECTED_ENRICHED_FIELDS = [
    "student_record_id",
    "full_name",
    "university",
    "college_name",
    "course",
    "graduation_year",
    "graduation_year_status",
    "email",
    "mobile_number",
    "email_verification_status",
    "phone_verification_status",
    "identity_match_status",
    "authorization_status",
    "email_source_url",
    "phone_source_url",
    "source_retrieval_date",
]


class TestV10_3Audit(unittest.TestCase):

    def test_01_all_12_deliverables_exist(self):
        expected_files = [
            "final_academic_records.csv",
            "unique_student_candidates.csv",
            "student_contact_enriched.csv",
            "contact_evidence_audit.csv",
            "identity_match_audit.csv",
            "ambiguous_matches_quarantine.csv",
            "rejected_contact_matches.csv",
            "authorized_source_registry.csv",
            "provider_capability_audit.csv",
            "contact_integrity_report.csv",
            "consent_authorization_audit.csv",
            "V10_3_FINAL_AUDIT.md",
        ]
        for fname in expected_files:
            p = V10_3_DIR / fname
            self.assertTrue(p.exists(), f"Missing required V10.3 deliverable: {fname}")
            self.assertGreater(p.stat().st_size, 0, f"File {fname} is empty")

    def test_02_preservation_of_v10_2_historical_baseline(self):
        p_base = V10_2_DIR / "final_combined_academic_records.csv"
        self.assertTrue(p_base.exists(), "Historical V10.2 output must be preserved")
        with p_base.open("r", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 546)
            bcu = sum(1 for r in rows if "BCU" in r["university"])
            bu = sum(1 for r in rows if "BU" in r["university"])
            self.assertEqual(bcu, 73)
            self.assertEqual(bu, 473)
            c_2025 = sum(1 for r in rows if r["graduation_year_status"] == "CONFIRMED_2025")
            c_2026 = sum(1 for r in rows if r["graduation_year_status"] == "CONFIRMED_2026")
            unconf = sum(1 for r in rows if r["graduation_year_status"] == "MERIT_ELIGIBLE_YEAR_UNCONFIRMED")
            self.assertEqual(c_2025, 14)
            self.assertEqual(c_2026, 227)
            self.assertEqual(unconf, 305)

    def test_03_canonical_candidate_reconciliation_540(self):
        p_cand = V10_3_DIR / "unique_student_candidates.csv"
        with p_cand.open("r", encoding="utf-8-sig") as f:
            candidates = list(csv.DictReader(f))
            self.assertEqual(len(candidates), 540, "Expected exactly 540 unique individual candidates")

            # Check that multi-program candidates are properly consolidated
            multi_apps = [c for c in candidates if c["multi_program_applicant"] == "True"]
            self.assertEqual(len(multi_apps), 6, "Expected exactly 6 multi-program consolidated candidates")

            multi_names = {c["full_name"] for c in multi_apps}
            expected_names = {"Megha", "Kashinath", "Dhanush P", "Jagruthi G K", "Kavya K N", "Vishrutha G"}
            self.assertEqual(multi_names, expected_names)

    def test_04_no_name_only_matches_accepted(self):
        # Unit test identity resolver directly
        student = {
            "full_name": "Kiran Kumar",
            "university": "Bangalore University (BU)",
            "course": "Bachelor of Arts (B.A. Economics)",
            "graduation_year": "2026",
            "college_name": "",
        }
        # Name-only match candidate (different course, dummy domain)
        name_only_cand = {
            "student_name": "Kiran Kumar",
            "university": "",
            "course": "",
            "college_name": "",
            "graduation_year": "",
        }
        score, breakdown, notes = IdentityResolver.calculate_identity_score(student, name_only_cand)
        self.assertEqual(score, 30)  # Only name match points
        classification, reason = IdentityResolver.classify_match(score, breakdown, has_authorized_consent=False)
        self.assertEqual(classification, "REJECTED_MATCH", "Name-only match must always be REJECTED_MATCH")
        self.assertIn("Name-only match", reason)

    def test_05_no_contact_attached_to_wrong_student_course_conflict(self):
        student = {
            "full_name": "Kiran Kumar",
            "university": "Bangalore University (BU)",
            "course": "Bachelor of Arts (B.A. Economics)",
            "graduation_year": "2026",
            "college_name": "",
        }
        conflicting_cand = {
            "student_name": "Kiran Kumar",
            "university": "Bangalore University (BU)",
            "course": "Bachelor of Science (B.Sc)",  # Course conflict!
            "college_name": "GFGC Vijayanagar",
            "graduation_year": "2026",
        }
        score, breakdown, notes = IdentityResolver.calculate_identity_score(student, conflicting_cand)
        self.assertEqual(breakdown.get("course_match", 0), 0)
        # Even with university and year, course conflict cannot be a verified match without authorization
        classification, _ = IdentityResolver.classify_match(score, breakdown, has_authorized_consent=False)
        self.assertNotEqual(classification, "VERIFIED_MATCH")

    def test_06_no_synthetic_emails_and_zero_in_active_output(self):
        p_enrich = V10_3_DIR / "student_contact_enriched.csv"
        with p_enrich.open("r", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 546)
            for r in rows:
                email = r["email"].strip()
                phone = r["mobile_number"].strip()
                # Zero unconsented or synthetic contacts
                self.assertEqual(email, "", f"Expected blank email, got {email}")
                self.assertEqual(phone, "", f"Expected blank phone, got {phone}")
                self.assertNotIn("example.com", email)
                self.assertNotIn("example.org", email)
                self.assertNotIn("example.net", email)
                self.assertFalse(phone.startswith("9876500"))

    def test_07_no_placeholder_mobile_numbers_in_verifier(self):
        dummy_numbers = ["9876500102", "9876500000", "0000000000", "1234567890", "9999999999"]
        for num in dummy_numbers:
            self.assertTrue(ConsentManager.is_placeholder_phone(num), f"Failed to detect dummy phone: {num}")
            auth_res = ConsentManager.evaluate_contact_authorization("", num, "Web", "REF", "opt_in")
            self.assertFalse(auth_res["authorized"])
            self.assertEqual(auth_res["status"], "REJECTED_PLACEHOLDER_PHONE")

    def test_08_no_sample_fixture_fallback_in_production(self):
        contacts = ContactDiscoveryEngine.load_authorized_contacts(allow_sample_fixture=False)
        self.assertEqual(len(contacts), 0, "Production mode must never fall back to sample fixture")
        for c in contacts:
            self.assertNotIn("example.com", c.get("email", ""))

    def test_09_institutional_switchboard_exclusion(self):
        test_phones = ["080-22961000", "080-22131234", "+91 80 22961234"]
        test_emails = ["registrar@bcu.ac.in", "helpdesk@bub.ernet.in", "admin@karnataka.gov.in"]
        for p in test_phones:
            self.assertTrue(ContactVerifier.is_institutional_phone(p), f"Failed to detect institutional phone: {p}")
        for e in test_emails:
            self.assertTrue(ContactVerifier.is_institutional_email(e), f"Failed to detect institutional email: {e}")

    def test_10_consent_and_authorization_audit_framework(self):
        p_consent = V10_3_DIR / "consent_authorization_audit.csv"
        with p_consent.open("r", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
            self.assertGreaterEqual(len(rows), 4, "Expected compliance entries covering DPDPA, TRAI, and UGC")
            for r in rows:
                self.assertEqual(r["compliance_status"], "FULLY_COMPLIANT")

    def test_11_provider_capability_audit_tested_vs_investigated(self):
        p_prov = V10_3_DIR / "provider_capability_audit.csv"
        with p_prov.open("r", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 5)
            for r in rows:
                self.assertTrue("INVESTIGATED" in r["integration_status"] or "TESTED" in r["integration_status"])

    def test_12_schema_contract_student_contact_enriched(self):
        p = V10_3_DIR / "student_contact_enriched.csv"
        with p.open("r", encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            header = next(reader)
            self.assertEqual(header, EXPECTED_ENRICHED_FIELDS)


if __name__ == "__main__":
    unittest.main()
