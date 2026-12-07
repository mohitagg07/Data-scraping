#!/usr/bin/env python3
"""Comprehensive test suite for Contact Enrichment Phase (V7).

Validates:
1. Deliverables existence in output/undergraduate_v7_enrichment/
2. Strict schema ordering of the 6 leading columns:
   full_name, college_name, mobile_number, email_address, university_name, programme_name
3. Preservation of all 182 canonical academic records without modification
4. Zero synthetic phone/email generation when authorized contacts are missing
5. Permission gating (unapproved basis rejected, restricted allowed_use rejected)
6. Conservative composite matching with authorized contact fixtures
7. Monitored identity collision groups blocked from automatic contact attachment
8. Undergraduate college mapping integrity (COLLEGE_NOT_CONFIRMED when evidence is absent)
9. Clear distinction between email syntax validation and mailbox ownership
10. Clear distinction between phone formatting and phone ownership
"""
import csv
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import pandas as pd

from authorized_contact_enrichment import (
    ALLOWED_BASES,
    ALLOWED_CONSENT,
    composite_key,
    normalize_phone_display,
    run_enrichment_phase,
    validate_email_syntax,
    validate_phone_format,
)

BASE_DIR = Path(__file__).resolve().parents[1]
V7_DIR = (BASE_DIR / "archive" / "historical_outputs" / "undergraduate_v7_enrichment") if (BASE_DIR / "archive" / "historical_outputs" / "undergraduate_v7_enrichment").exists() else (BASE_DIR / "output" / "undergraduate_v7_enrichment")
V6_ACADEMIC_CSV = BASE_DIR / "output" / "undergraduate_v6" / "public_undergraduate_records.csv"
COLLISION_CSV = BASE_DIR / "output" / "undergraduate_v6" / "identity_collision_audit.csv"
COLLEGE_MASTER = BASE_DIR / "output" / "undergraduate_v6" / "college_master.csv"
SOURCE_INVENTORY = BASE_DIR / "output" / "undergraduate_v6" / "source_inventory.csv"


class ContactEnrichmentV7Tests(unittest.TestCase):
    def test_01_all_nine_v7_deliverables_exist(self):
        """All 9 required files exist under output/undergraduate_v7_enrichment/."""
        expected_files = [
            "student_contact_enriched.csv",
            "enrichment_match_audit.csv",
            "unmatched_authorized_contacts.csv",
            "ambiguous_contact_matches.csv",
            "email_validation_report.csv",
            "college_enrichment.csv",
            "source_inventory.csv",
            "enrichment_quality_report.csv",
            "RUN_REPORT_ENRICHMENT.md",
        ]
        for fname in expected_files:
            target = V7_DIR / fname
            self.assertTrue(target.exists(), f"Missing required V7 deliverable: {fname}")
            self.assertGreater(target.stat().st_size, 0, f"File is empty: {fname}")

    def test_02_student_contact_enriched_schema_and_ordering(self):
        """First 6 columns in student_contact_enriched.csv must match client priority order exactly."""
        csv_path = V7_DIR / "student_contact_enriched.csv"
        df = pd.read_csv(csv_path, dtype=str, keep_default_na=False)
        expected_first_six = [
            "full_name",
            "college_name",
            "mobile_number",
            "email_address",
            "university_name",
            "programme_name",
        ]
        actual_cols = list(df.columns[:6])
        self.assertEqual(actual_cols, expected_first_six, f"Header ordering mismatch. Expected: {expected_first_six}, Got: {actual_cols}")

    def test_03_preserves_canonical_v6_record_count_and_provenance(self):
        """student_contact_enriched.csv has exactly 182 rows matching V6 public_undergraduate_records.csv."""
        v6_df = pd.read_csv(V6_ACADEMIC_CSV, dtype=str, keep_default_na=False)
        v7_df = pd.read_csv(V7_DIR / "student_contact_enriched.csv", dtype=str, keep_default_na=False)
        self.assertEqual(len(v7_df), len(v6_df), f"Row count changed: {len(v7_df)} vs {len(v6_df)}")
        self.assertEqual(len(v7_df), 182, "Target canonical record count should be exactly 182")

        # Verify academic source URLs and record IDs match 1-to-1
        self.assertEqual(
            list(v7_df["record_id"]),
            list(v6_df["record_id"]),
            "Record IDs must preserve exact order from canonical V6 dataset"
        )
        self.assertEqual(
            list(v7_df["academic_source_url"]),
            list(v6_df["academic_source_url"]),
            "Academic source URLs must preserve exact provenance"
        )

    def test_04_zero_synthetic_contacts_and_clean_blank_fields(self):
        """Without authorized_contacts.csv, mobile and email are blank; no placeholders."""
        v7_df = pd.read_csv(V7_DIR / "student_contact_enriched.csv", dtype=str, keep_default_na=False)
        self.assertTrue((v7_df["mobile_number"] == "").all(), "All mobile numbers must be empty strings, not synthetic digits")
        self.assertTrue((v7_df["email_address"] == "").all(), "All email addresses must be empty strings, not synthetic emails")

        # Verify identity match status reflects unsupplied contacts
        self.assertTrue((v7_df["identity_match_status"] == "NO_MATCH").all())
        self.assertTrue((v7_df["contact_permission_status"] == "NO_AUTHORIZED_CONTACT_SUPPLIED").all())

    def test_05_college_not_confirmed_without_independent_evidence(self):
        """Undergraduate college is left blank and marked COLLEGE_NOT_CONFIRMED without evidence."""
        v7_df = pd.read_csv(V7_DIR / "student_contact_enriched.csv", dtype=str, keep_default_na=False)
        self.assertTrue((v7_df["college_name"] == "").all(), "college_name must be blank when unconfirmed")
        self.assertTrue((v7_df["college_verification_status"] == "COLLEGE_NOT_CONFIRMED").all())

        clg_df = pd.read_csv(V7_DIR / "college_enrichment.csv", dtype=str, keep_default_na=False)
        self.assertEqual(len(clg_df), 182)
        self.assertTrue((clg_df["college_verification_status"] == "COLLEGE_NOT_CONFIRMED").all())

    def test_06_ambiguous_collision_groups_protected(self):
        """Cross-department collision names are tracked in ambiguous_contact_matches.csv."""
        ambig_df = pd.read_csv(V7_DIR / "ambiguous_contact_matches.csv", dtype=str, keep_default_na=False)
        self.assertEqual(len(ambig_df), 5, "5 monitored collision groups should be listed")
        collision_names = set(ambig_df["normalized_name"])
        expected_collision_names = {
            "akarsh sanjay kumar k a",
            "bindu c",
            "dhanush p",
            "jagruthi g k",
            "sandhya s",
        }
        self.assertEqual(collision_names, expected_collision_names)

    def test_07_permission_gating_rejects_unauthorized_basis_or_restricted_purpose(self):
        """Enrichment logic rejects unauthorized sources and negative purpose statements."""
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            acad_csv = td_path / "acad.csv"
            contacts_csv = td_path / "contacts.csv"
            out_dir = td_path / "out"

            # 1 canonical student
            pd.DataFrame([{
                "record_id": "REC-001",
                "full_name": "Deepa K",
                "university_name": "Bangalore University (BU)",
                "programme_name": "Bachelor of Science (B.Sc)",
                "graduation_year": "2026",
                "academic_source_url": "https://example.org/pg",
                "source_department_or_campus": "BU Campus",
            }]).to_csv(acad_csv, index=False)

            # Contact with unapproved basis
            pd.DataFrame([{
                "student_name": "Deepa K",
                "university": "Bangalore University (BU)",
                "programme": "Bachelor of Science (B.Sc)",
                "graduation_year": "2026",
                "mobile_number": "9876543210",
                "email_id": "deepa@example.com",
                "contact_source": "Random Directory",
                "permission_basis": "public_scrape",
                "permission_reference": "REF-001",
                "allowed_use": "marketing",
                "consent_status": "authorized",
            }]).to_csv(contacts_csv, index=False)

            res = run_enrichment_phase(acad_csv, contacts_csv, out_dir, COLLISION_CSV, COLLEGE_MASTER, SOURCE_INVENTORY)
            self.assertEqual(res["matched_contacts"], 0)
            self.assertEqual(res["mobile_count"], 0)

            enriched = pd.read_csv(out_dir / "student_contact_enriched.csv", dtype=str, keep_default_na=False)
            self.assertEqual(enriched.loc[0, "mobile_number"], "")
            self.assertEqual(enriched.loc[0, "email_address"], "")

    def test_08_authorized_composite_match_attaches_and_audits_correctly(self):
        """Valid authorized contact attaches contact details and separates validation from ownership."""
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            acad_csv = td_path / "acad.csv"
            contacts_csv = td_path / "contacts.csv"
            out_dir = td_path / "out"

            pd.DataFrame([{
                "record_id": "REC-002",
                "full_name": "Suresh Kumar N",
                "university_name": "Bengaluru City University (BCU)",
                "programme_name": "Bachelor of Commerce (B.Com)",
                "graduation_year": "2026",
                "academic_source_url": "https://example.org/bcu",
                "source_department_or_campus": "Commerce Campus",
            }]).to_csv(acad_csv, index=False)

            pd.DataFrame([{
                "student_name": "Suresh Kumar N",
                "university": "Bengaluru City University (BCU)",
                "programme": "Bachelor of Commerce (B.Com)",
                "graduation_year": "2026",
                "college_name": "Government First Grade College, Bengaluru",
                "mobile_number": "9123456780",
                "email_id": "suresh.kumar@example.ac.in",
                "contact_source": "Official Placement Opt-In",
                "contact_source_url": "https://example.ac.in/placement",
                "permission_basis": "student_opt_in",
                "permission_reference": "OPT-BCU-2026-089",
                "allowed_use": "Career outreach and education opportunities",
                "consent_status": "granted",
            }]).to_csv(contacts_csv, index=False)

            res = run_enrichment_phase(acad_csv, contacts_csv, out_dir, COLLISION_CSV, COLLEGE_MASTER, SOURCE_INVENTORY)
            self.assertEqual(res["matched_contacts"], 1)
            self.assertEqual(res["mobile_count"], 1)
            self.assertEqual(res["email_count"], 1)

            enriched = pd.read_csv(out_dir / "student_contact_enriched.csv", dtype=str, keep_default_na=False)
            row = enriched.iloc[0]
            self.assertEqual(row["full_name"], "Suresh Kumar N")
            self.assertEqual(row["college_name"], "Government First Grade College, Bengaluru")
            self.assertEqual(row["mobile_number"], "9123456780")
            self.assertEqual(row["email_address"], "suresh.kumar@example.ac.in")
            self.assertEqual(row["identity_match_status"], "EXACT_COMPOSITE_MATCH")
            self.assertEqual(row["email_verification_status"], "SYNTAX_VALID_DELIVERABILITY_AND_OWNERSHIP_UNVERIFIED")
            self.assertEqual(row["phone_verification_status"], "FORMAT_VALID_OWNERSHIP_UNVERIFIED")

    def test_09_collision_group_candidate_blocked_from_auto_attachment(self):
        """A candidate whose name belongs to a collision group cannot be auto-attached without unique ID."""
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            acad_csv = td_path / "acad.csv"
            contacts_csv = td_path / "contacts.csv"
            out_dir = td_path / "out"

            # Bindu C is one of the 5 collision groups in identity_collision_audit.csv
            pd.DataFrame([{
                "record_id": "REC-003",
                "full_name": "Bindu C",
                "university_name": "Bangalore University (BU)",
                "programme_name": "Bachelor of Science (B.Sc)",
                "graduation_year": "2026",
                "academic_source_url": "https://example.org/bu",
                "source_department_or_campus": "Chemistry",
            }]).to_csv(acad_csv, index=False)

            pd.DataFrame([{
                "student_name": "Bindu C",
                "university": "Bangalore University (BU)",
                "programme": "Bachelor of Science (B.Sc)",
                "graduation_year": "2026",
                "mobile_number": "9876543210",
                "email_id": "bindu.c@example.com",
                "contact_source": "Opt-in",
                "contact_source_url": "https://example.org/optin",
                "permission_basis": "student_opt_in",
                "permission_reference": "OPT-001",
                "allowed_use": "education opportunities",
                "consent_status": "granted",
            }]).to_csv(contacts_csv, index=False)

            res = run_enrichment_phase(acad_csv, contacts_csv, out_dir, COLLISION_CSV, COLLEGE_MASTER, SOURCE_INVENTORY)
            self.assertEqual(res["ambiguous_count"], 1)
            self.assertEqual(res["matched_contacts"], 0)

            enriched = pd.read_csv(out_dir / "student_contact_enriched.csv", dtype=str, keep_default_na=False)
            self.assertEqual(enriched.loc[0, "mobile_number"], "")
            self.assertEqual(enriched.loc[0, "email_address"], "")
            self.assertEqual(enriched.loc[0, "identity_match_status"], "AMBIGUOUS_IDENTITY")

    def test_10_email_and_phone_validation_functions(self):
        """Validate standalone helper functions for email syntax and phone format."""
        # Email syntax
        self.assertTrue(validate_email_syntax("student.name@university.ac.in"))
        self.assertTrue(validate_email_syntax("user123+tag@gmail.com"))
        self.assertFalse(validate_email_syntax("invalid-email"))
        self.assertFalse(validate_email_syntax("@missingusername.com"))
        self.assertFalse(validate_email_syntax("spaces in@email.com"))

        # Phone format
        self.assertTrue(validate_phone_format("9876543210"))
        self.assertTrue(validate_phone_format("+91 9876543210"))
        self.assertTrue(validate_phone_format("09876543210"))
        self.assertFalse(validate_phone_format("1234567890"))  # Does not start with 6-9
        self.assertFalse(validate_phone_format("98765"))       # Missing digits
        self.assertFalse(validate_phone_format("abcdefghij"))  # Non-numeric


if __name__ == "__main__":
    unittest.main()
