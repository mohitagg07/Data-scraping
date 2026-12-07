"""Automated test suite for BCU + BU V10.6 Student Contact Acquisition deliverables."""
from __future__ import annotations

import csv
from pathlib import Path
import unittest

from bcu_bu_v10_6_pipeline import inspect_existing_backend, run_v10_6_pipeline

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_V10_6 = BASE_DIR / "output" / "v10_6"


class TestV10_6ContactAcquisition(unittest.TestCase):
    """Test suite verifying V10.6 primary deliverable, schema, restrictions, and metrics."""

    @classmethod
    def setUpClass(cls) -> None:
        # Run pipeline once to ensure deliverables exist
        run_v10_6_pipeline()

    def test_backend_inspection(self) -> None:
        """Verify inspection of existing backend, persistence, and delivery modes."""
        status = inspect_existing_backend()
        self.assertTrue(status["fastapi_endpoints_functional"])
        self.assertTrue(status["sqlite_persistence_functional"])
        self.assertTrue(status["email_token_generation_functional"])
        self.assertTrue(status["phone_otp_generation_functional"])
        self.assertTrue(status["rate_limiting_functional"])
        self.assertTrue(status["opt_out_consent_withdrawal_functional"])
        self.assertIn(status["live_delivery_mode"], ("configured_provider", "development_mode_unverified"))

    def test_primary_deliverable_schema_and_counts(self) -> None:
        """Verify output/v10_6/student_contacts.csv exists with exact 9 fields and 540 rows."""
        csv_path = OUTPUT_V10_6 / "student_contacts.csv"
        self.assertTrue(csv_path.exists())

        with open(csv_path, encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames or []
            rows = list(reader)

        expected_fields = [
            "student_name",
            "university",
            "college_name",
            "student_email",
            "student_mobile",
            "email_verification_status",
            "mobile_verification_status",
            "contact_source",
            "consent_status",
        ]
        self.assertEqual(fieldnames, expected_fields)
        self.assertEqual(len(rows), 540)

    def test_strict_restrictions_and_blank_handling(self) -> None:
        """Verify strict non-guessing: unregistered students have blank contacts."""
        csv_path = OUTPUT_V10_6 / "student_contacts.csv"
        with open(csv_path, encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))

        # Check that unregistered students have blank email/mobile and awaiting status
        for r in rows:
            if not r["student_email"] and not r["student_mobile"]:
                self.assertEqual(r["student_email"], "")
                self.assertEqual(r["student_mobile"], "")
                self.assertEqual(r["email_verification_status"], "AWAITING_STUDENT_OPT_IN")
                self.assertEqual(r["mobile_verification_status"], "AWAITING_STUDENT_OPT_IN")
                self.assertEqual(r["consent_status"], "NO_DIRECT_CONSENT")
            else:
                # If contact is present, verify it is not a dummy fixture
                self.assertNotIn("example.com", r["student_email"].lower())
                self.assertNotIn("sample.com", r["student_email"].lower())
                self.assertFalse(r["student_mobile"].startswith("9876500"))

    def test_independent_verification_statuses(self) -> None:
        """Verify email and mobile verification statuses are kept completely separate."""
        csv_path = OUTPUT_V10_6 / "student_contacts.csv"
        with open(csv_path, encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))

        for r in rows:
            em_status = r["email_verification_status"]
            ph_status = r["mobile_verification_status"]

            # Must be valid separate statuses
            self.assertIn(
                em_status,
                ("VERIFIED_TOKEN_CONFIRMED", "PENDING_EMAIL_VERIFICATION", "AWAITING_STUDENT_OPT_IN", "NOT_PROVIDED"),
            )
            self.assertIn(
                ph_status,
                ("VERIFIED_OTP_CONFIRMED", "PENDING_OTP_VERIFICATION", "AWAITING_STUDENT_OPT_IN", "NOT_PROVIDED"),
            )

    def test_tpo_distribution_guide_generated(self) -> None:
        """Verify output/v10_6/tpo_distribution_guide.csv contains 50 verified college links."""
        tpo_guide = OUTPUT_V10_6 / "tpo_distribution_guide.csv"
        self.assertTrue(tpo_guide.exists())

        with open(tpo_guide, encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))

        self.assertEqual(len(rows), 50)
        for r in rows:
            self.assertTrue(r["student_registration_url"].startswith("http"))
            self.assertTrue(r["source_url"].startswith("http"))

    def test_contact_report_seven_figures(self) -> None:
        """Verify V10_6_CONTACT_REPORT.md presents the 7 core figures requested in Section 5."""
        report_path = OUTPUT_V10_6 / "V10_6_CONTACT_REPORT.md"
        self.assertTrue(report_path.exists())

        with open(report_path, encoding="utf-8") as f:
            text = f.read()

        self.assertIn("Total students in the original list", text)
        self.assertIn("Students who voluntarily registered", text)
        self.assertIn("Verified email addresses", text)
        self.assertIn("Verified mobile numbers", text)
        self.assertIn("Students with both verified email and mobile", text)
        self.assertIn("Contacts awaiting verification", text)
        self.assertIn("Rejected or ambiguous contact submissions", text)
        self.assertIn("540", text)


if __name__ == "__main__":
    unittest.main()
