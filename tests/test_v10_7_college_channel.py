"""Test suite for V10.7 College-Level Bulk Student Data Acquisition Channel (Evidence-Audited)."""
from __future__ import annotations

import csv
from pathlib import Path
import unittest

import pandas as pd

from v10_7_engine.college_partnership_channel import CollegePartnershipChannelEngine

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "output" / "v10_7"


class TestCollegePartnershipChannel(unittest.TestCase):
    """Verify college partnership prospect generation, scoring, and tracking."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.engine = CollegePartnershipChannelEngine()
        cls.results = cls.engine.process_and_generate_prospects()

    def test_01_all_484_colleges_processed(self) -> None:
        """Requirement: All 484 college master records are processed."""
        self.assertEqual(self.results["total_colleges_processed"], 484)
        df = pd.read_csv(self.engine.prospects_csv)
        self.assertEqual(len(df), 484)

    def test_02_prospects_schema_and_fields(self) -> None:
        """Requirement: Prospects CSV contains complete institutional contact metadata and evidence fields."""
        df = pd.read_csv(self.engine.prospects_csv)
        required_cols = [
            "prospect_id", "college_name", "university", "city", "district",
            "college_type", "management_type", "priority_tier",
            "tpo_or_officer_name", "official_contact_designation",
            "published_institutional_email", "published_official_office_number",
            "verification_status", "exact_evidence_supporting_contact", "date_checked",
            "official_website", "source_url",
            "actual_published_ug_enrollment", "enrollment_source_and_year",
            "estimated_enrollment", "actual_authorized_records_received",
            "complete_eligible_leads", "partnership_potential_records"
        ]
        for col in required_cols:
            self.assertIn(col, df.columns, f"Missing required column: {col}")

    def test_03_priority_tiers_and_verification_statuses(self) -> None:
        """Requirement: Colleges are categorized into evidence-based tiers and strict verification statuses."""
        df = pd.read_csv(self.engine.prospects_csv)
        tiers = set(df["priority_tier"].unique())
        self.assertIn("TIER_1_TOP_PRIORITY_VERIFIED_TPO", tiers)
        self.assertIn("TIER_2_HIGH_PRIORITY_GOVT_COLLEGE", tiers)
        self.assertIn("TIER_3_AFFILIATED_DEGREE_COLLEGE", tiers)

        statuses = set(df["verification_status"].unique())
        self.assertIn("VERIFIED_OFFICIAL", statuses)
        self.assertIn("INSTITUTIONAL_CONTACT_ONLY", statuses)
        self.assertIn("UNVERIFIED", statuses)

        # Tier 1 should be at the top of the sorted prospects
        first_row = df.iloc[0]
        self.assertEqual(first_row["priority_tier"], "TIER_1_TOP_PRIORITY_VERIFIED_TPO")
        self.assertEqual(first_row["verification_status"], "VERIFIED_OFFICIAL")

    def test_03b_unverified_and_government_contacts_do_not_export_generated_emails(self) -> None:
        """Generated email patterns must never be represented as published contacts."""
        df = pd.read_csv(self.engine.prospects_csv).fillna("")
        unverified = df[df["verification_status"] == "UNVERIFIED"]
        self.assertGreater(len(unverified), 0)
        self.assertTrue((unverified["published_institutional_email"] == "").all())

        government = df[
            df["exact_evidence_supporting_contact"].str.contains(
                "No direct college TPO email", case=False, na=False
            )
        ]
        self.assertGreater(len(government), 0)
        self.assertTrue((government["published_institutional_email"] == "").all())

    def test_04_lead_potential_and_zero_actual_records(self) -> None:
        """Requirement: Zero actual student records received; published enrollment distinguished from unknown."""
        df = pd.read_csv(self.engine.prospects_csv)
        # All records must have actual_authorized_records_received == 0
        self.assertTrue((df["actual_authorized_records_received"] == 0).all())
        self.assertTrue((df["complete_eligible_leads"] == 0).all())

        # Check published enrollment exists for high enrollment colleges like Mount Carmel
        mcc_row = df[df["college_name"].str.contains("Mount Carmel", case=False, na=False)].iloc[0]
        self.assertEqual(str(mcc_row["actual_published_ug_enrollment"]), "2200")
        self.assertIn("Registry", str(mcc_row["enrollment_source_and_year"]))

    def test_05_partnership_conversation_tracker_schema(self) -> None:
        """Requirement: Conversation tracker initialized with verification status and zero records received."""
        self.assertTrue(self.engine.tracker_csv.exists())
        df = pd.read_csv(self.engine.tracker_csv)
        self.assertEqual(len(df), 484)
        expected_cols = [
            "tracker_id", "college_name", "contact_designation", "contact_details",
            "verification_status", "outreach_date", "response", "interest_status",
            "data_sharing_permission_status", "agreement_status",
            "actual_published_enrollment", "expected_eligible_records",
            "actual_records_received", "complete_eligible_leads",
            "next_follow_up_date", "notes"
        ]
        self.assertEqual(list(df.columns), expected_cols)
        # Verify initial tracking status and zero actual records received
        self.assertEqual(df.iloc[0]["interest_status"], "READY_FOR_OUTREACH")
        self.assertTrue((df["actual_records_received"] == 0).all())
        self.assertTrue((df["complete_eligible_leads"] == 0).all())

    def test_06_outreach_templates_generated_without_unsupported_claims(self) -> None:
        """Requirement: Professional outreach templates generated; unsupported UGC/AICTE claims removed."""
        self.assertTrue(self.engine.templates_md.exists())
        content = self.engine.templates_md.read_text(encoding="utf-8")
        self.assertIn("Template 1: For Training & Placement Officers (TPOs)", content)
        self.assertIn("Template 2: For Placement Cell Heads & Convenors", content)
        self.assertIn("Template 3: For College Principals & Directors", content)
        self.assertIn("Template 4: For Career Services & Student Affairs Teams", content)
        self.assertIn("Option A (Authorized Student Inquiry Dataset)", content)
        self.assertIn("Option B (Institutional Announcement & Sponsored Masterclass)", content)
        self.assertIn("DPDP Act 2023", content)

        # STRICT VALIDATION: Unsupported regulatory claims MUST NOT exist in templates
        self.assertNotIn("UGC-entitled", content)
        self.assertNotIn("AICTE-approved", content)


if __name__ == "__main__":
    unittest.main()
