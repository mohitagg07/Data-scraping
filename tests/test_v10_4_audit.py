"""Automated test suite for BCU + BU V10.4 audit deliverables."""
from __future__ import annotations

import csv
from pathlib import Path
import unittest

from v10_4_engine.identity_resolver import IdentityResolver

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_V10_4 = (BASE_DIR / "archive" / "historical_outputs" / "v10_4") if (BASE_DIR / "archive" / "historical_outputs" / "v10_4").exists() else (BASE_DIR / "output" / "v10_4")


class TestV10_4AuditDeliverables(unittest.TestCase):
    """Rigorous test cases verifying V10.4 deliverables and user requirements."""

    def test_candidate_id_synchronization(self) -> None:
        """Verify candidate IDs are synchronized between CSV and report."""
        cand_csv = OUTPUT_V10_4 / "unique_student_candidates.csv"
        academic_csv = OUTPUT_V10_4 / "final_academic_records.csv"
        report_md = OUTPUT_V10_4 / "V10_4_FINAL_AUDIT.md"

        self.assertTrue(cand_csv.exists())
        self.assertTrue(academic_csv.exists())
        self.assertTrue(report_md.exists())

        with open(cand_csv, encoding="utf-8-sig") as f:
            cands = {row["canonical_candidate_id"]: row for row in csv.DictReader(f)}

        # Verified mappings:
        self.assertEqual(cands["CAND-BU-0001"]["full_name"], "Megha")
        self.assertEqual(cands["CAND-BU-0002"]["full_name"], "Kashinath")
        self.assertEqual(cands["CAND-BU-0003"]["full_name"], "Dhanush P")
        self.assertEqual(cands["CAND-BU-0004"]["full_name"], "Jagruthi G K")
        self.assertEqual(cands["CAND-BU-0005"]["full_name"], "Kavya K N")
        self.assertEqual(cands["CAND-BU-0006"]["full_name"], "Vishrutha G")

        # Check in final_academic_records.csv
        with open(academic_csv, encoding="utf-8-sig") as f:
            academic = list(csv.DictReader(f))

        dhanush_rows = [r for r in academic if r["full_name"] == "Dhanush P"]
        self.assertEqual(len(dhanush_rows), 2)
        for r in dhanush_rows:
            self.assertEqual(r["canonical_candidate_id"], "CAND-BU-0003")

        megha_rows = [r for r in academic if r["full_name"] == "Megha"]
        self.assertEqual(len(megha_rows), 2)
        for r in megha_rows:
            self.assertEqual(r["canonical_candidate_id"], "CAND-BU-0001")

        # Check in V10_4_FINAL_AUDIT.md
        with open(report_md, encoding="utf-8") as f:
            report_text = f.read()

        self.assertIn("**Megha**", report_text)
        self.assertIn("**CAND-BU-0001**", report_text)
        self.assertIn("**Dhanush P**", report_text)
        self.assertIn("**CAND-BU-0003**", report_text)

    def test_dual_denominators(self) -> None:
        """Verify both denominators (546 academic rows vs 540 unique candidates)."""
        cand_csv = OUTPUT_V10_4 / "unique_student_candidates.csv"
        academic_csv = OUTPUT_V10_4 / "final_academic_records.csv"

        with open(academic_csv, encoding="utf-8-sig") as f:
            academic = list(csv.DictReader(f))
        with open(cand_csv, encoding="utf-8-sig") as f:
            cands = list(csv.DictReader(f))

        # Denominator A: Academic Source Rows (546)
        self.assertEqual(len(academic), 546)
        row_2025 = sum(1 for r in academic if r["graduation_year_status"] == "CONFIRMED_2025")
        row_2026 = sum(1 for r in academic if r["graduation_year_status"] == "CONFIRMED_2026")
        row_unconf = sum(1 for r in academic if r["graduation_year_status"] == "MERIT_ELIGIBLE_YEAR_UNCONFIRMED")
        self.assertEqual(row_2025, 14)
        self.assertEqual(row_2026, 227)
        self.assertEqual(row_unconf, 305)

        # Denominator B: Unique Student Candidates (540)
        self.assertEqual(len(cands), 540)
        cand_2025 = sum(1 for c in cands if c["graduation_year_status"] == "CONFIRMED_2025")
        cand_2026 = sum(1 for c in cands if c["graduation_year_status"] == "CONFIRMED_2026")
        cand_unconf = sum(1 for c in cands if c["graduation_year_status"] == "MERIT_ELIGIBLE_YEAR_UNCONFIRMED")
        self.assertEqual(cand_2025, 14)
        self.assertEqual(cand_2026, 225)
        self.assertEqual(cand_unconf, 301)

    def test_true_eight_attribute_scoring(self) -> None:
        """Verify identity_match_audit.csv has all 8 component score columns totaling 100 points."""
        audit_csv = OUTPUT_V10_4 / "identity_match_audit.csv"
        self.assertTrue(audit_csv.exists())

        with open(audit_csv, encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            fieldnames = set(reader.fieldnames or [])
            rows = list(reader)

        required_cols = [
            "name_score",
            "university_score",
            "college_score",
            "course_score",
            "batch_score",
            "provenance_score",
            "identifier_score",
            "consent_score",
            "total_composite_score",
        ]
        for col in required_cols:
            self.assertIn(col, fieldnames)

        # Weight ceilings check
        self.assertEqual(
            IdentityResolver.WEIGHT_NAME
            + IdentityResolver.WEIGHT_UNIVERSITY
            + IdentityResolver.WEIGHT_COLLEGE
            + IdentityResolver.WEIGHT_COURSE
            + IdentityResolver.WEIGHT_BATCH
            + IdentityResolver.WEIGHT_PROVENANCE
            + IdentityResolver.WEIGHT_IDENTIFIER
            + IdentityResolver.WEIGHT_CONSENT,
            100,
        )

        # Check total evaluations
        self.assertEqual(len(rows), 1092)

    def test_zero_synthetic_contacts(self) -> None:
        """Verify zero unconsented or synthetic contacts attached to active student records."""
        enriched_csv = OUTPUT_V10_4 / "student_contact_enriched.csv"
        self.assertTrue(enriched_csv.exists())

        with open(enriched_csv, encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))

        self.assertEqual(len(rows), 546)
        for r in rows:
            self.assertEqual(r["email"], "")
            self.assertEqual(r["mobile_number"], "")
            self.assertEqual(r["email_source_url"], "")
            self.assertEqual(r["phone_source_url"], "")
            self.assertEqual(r["authorization_status"], "UNAUTHORIZED_PUBLIC_ACADEMIC_RECORD")
            self.assertEqual(r["verification_status"], "NO_AUTHORIZED_CONTACT_FOUND")

    def test_workflow_artifacts_exist(self) -> None:
        """Verify Workflow 1 and Workflow 2 artifacts exist with complete structure."""
        landing_page = OUTPUT_V10_4 / "opt_in_campaign_template.html"
        tpo_kit = OUTPUT_V10_4 / "tpo_institutional_partnership_kit.csv"

        self.assertTrue(landing_page.exists())
        self.assertTrue(tpo_kit.exists())

        with open(landing_page, encoding="utf-8") as f:
            html = f.read()
        self.assertIn("Digital Personal Data Protection (DPDPA 2023) Notice", html)
        self.assertIn("Bengaluru City University (BCU)", html)
        self.assertIn("Bangalore University (BU)", html)

        with open(tpo_kit, encoding="utf-8-sig") as f:
            tpo_rows = list(csv.DictReader(f))
        self.assertGreaterEqual(len(tpo_rows), 10)
        self.assertIn("university", tpo_rows[0])
        self.assertIn("official_email", tpo_rows[0])


if __name__ == "__main__":
    unittest.main()
