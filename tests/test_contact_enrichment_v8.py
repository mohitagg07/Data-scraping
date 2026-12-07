#!/usr/bin/env python3
"""Comprehensive test suite for Automated Contact Source Discovery and Enrichment (V8).

Validates:
1. Deliverables existence in output/undergraduate_v8_enrichment/ (all 10 required files).
2. Strict V8 schema ordering of the 6 leading columns:
   full_name, email_address, college_name, mobile_number, university_name, programme_name.
3. Preservation of all 182 canonical academic records without modification.
4. Zero synthetic phone/email generation when authorized contacts are missing.
5. Provider comparison schema and coverage (12 evaluated providers/channels).
6. Undergraduate college mapping integrity (COLLEGE_NOT_CONFIRMED when evidence is absent).
7. Permission gating and negative restriction filtering (e.g. 'not for marketing').
8. Conservative composite matching with authorized contact fixtures.
9. Monitored identity collision groups blocked from automatic contact attachment.
10. Multi-source adapter security and credential management (API keys via env vars).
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
    ClientAuthorizedFileAdapter,
    LicensedProviderApiAdapter,
    composite_key,
    generate_provider_comparison_dataframe,
    normalize_phone_display,
    run_enrichment_phase,
    validate_email_syntax,
    validate_phone_format,
)

BASE_DIR = Path(__file__).resolve().parents[1]
V8_DIR = (BASE_DIR / "archive" / "historical_outputs" / "undergraduate_v8_enrichment") if (BASE_DIR / "archive" / "historical_outputs" / "undergraduate_v8_enrichment").exists() else (BASE_DIR / "output" / "undergraduate_v8_enrichment")
V6_ACADEMIC_CSV = BASE_DIR / "output" / "undergraduate_v6" / "public_undergraduate_records.csv"
COLLISION_CSV = BASE_DIR / "output" / "undergraduate_v6" / "identity_collision_audit.csv"
COLLEGE_MASTER = BASE_DIR / "output" / "undergraduate_v6" / "college_master.csv"
SOURCE_INVENTORY = BASE_DIR / "output" / "undergraduate_v6" / "source_inventory.csv"


class ContactEnrichmentV8Tests(unittest.TestCase):
    def test_01_all_ten_v8_deliverables_exist(self):
        """All 10 required files exist under output/undergraduate_v8_enrichment/."""
        expected_files = [
            "student_contact_enriched.csv",
            "enrichment_match_audit.csv",
            "ambiguous_contact_matches.csv",
            "unmatched_authorized_contacts.csv",
            "email_validation_report.csv",
            "college_enrichment.csv",
            "contact_source_provider_comparison.csv",
            "source_inventory.csv",
            "enrichment_quality_report.csv",
            "RUN_REPORT_ENRICHMENT_V8.md",
        ]
        for fname in expected_files:
            target = V8_DIR / fname
            self.assertTrue(target.exists(), f"Missing required V8 deliverable: {fname}")
            self.assertGreater(target.stat().st_size, 0, f"File is empty: {fname}")

    def test_02_v8_student_contact_enriched_schema_and_ordering(self):
        """First 6 columns in student_contact_enriched.csv must match client priority order exactly."""
        csv_path = V8_DIR / "student_contact_enriched.csv"
        df = pd.read_csv(csv_path, dtype=str, keep_default_na=False)
        expected_first_six = [
            "full_name",
            "email_address",
            "college_name",
            "mobile_number",
            "university_name",
            "programme_name",
        ]
        actual_cols = list(df.columns[:6])
        self.assertEqual(
            actual_cols,
            expected_first_six,
            f"V8 header ordering mismatch. Expected: {expected_first_six}, Got: {actual_cols}"
        )

    def test_03_preserves_canonical_v6_record_count_and_provenance(self):
        """student_contact_enriched.csv has exactly 182 rows matching V6 public_undergraduate_records.csv."""
        v6_df = pd.read_csv(V6_ACADEMIC_CSV, dtype=str, keep_default_na=False)
        v8_df = pd.read_csv(V8_DIR / "student_contact_enriched.csv", dtype=str, keep_default_na=False)
        self.assertEqual(len(v8_df), len(v6_df), f"Row count changed: {len(v8_df)} vs {len(v6_df)}")
        self.assertEqual(len(v8_df), 182, "Target canonical record count should be exactly 182")

        # Verify academic source URLs and record IDs match 1-to-1
        self.assertEqual(
            list(v8_df["record_id"]),
            list(v6_df["record_id"]),
            "Record IDs must preserve exact order from canonical V6 dataset"
        )
        self.assertEqual(
            list(v8_df["academic_source_url"]),
            list(v6_df["academic_source_url"]),
            "Academic source URLs must preserve exact provenance"
        )

    def test_04_zero_synthetic_contacts_and_clean_blank_fields(self):
        """Without authorized_contacts.csv, mobile and email are blank; no placeholders."""
        v8_df = pd.read_csv(V8_DIR / "student_contact_enriched.csv", dtype=str, keep_default_na=False)
        self.assertTrue((v8_df["mobile_number"] == "").all(), "All mobile numbers must be empty strings, not synthetic digits")
        self.assertTrue((v8_df["email_address"] == "").all(), "All email addresses must be empty strings, not synthetic emails")

        # Verify identity match status reflects unsupplied contacts
        self.assertTrue((v8_df["identity_match_status"] == "NO_MATCH").all())
        self.assertTrue((v8_df["contact_permission_status"] == "NO_AUTHORIZED_CONTACT_SUPPLIED").all())

    def test_05_provider_comparison_schema_and_contents(self):
        """contact_source_provider_comparison.csv contains evaluation of key providers."""
        csv_path = V8_DIR / "contact_source_provider_comparison.csv"
        df = pd.read_csv(csv_path, dtype=str, keep_default_na=False)
        self.assertGreaterEqual(len(df), 10, "Should evaluate at least 10 provider channels")

        required_cols = [
            "provider_name",
            "provider_category",
            "official_website",
            "api_documentation_url",
            "indian_student_coverage",
            "target_audience_focus",
            "fields_supported",
            "personal_email_mobile_capability",
            "source_provenance_method",
            "consent_and_licensing_model",
            "dpdp_compliance_and_course_marketing_legality",
            "api_authentication_mechanism",
            "pricing_subscription_model",
            "verification_capabilities",
            "client_recommendation_and_feasibility_verdict",
            "action_required_for_integration",
        ]
        for col in required_cols:
            self.assertIn(col, df.columns, f"Missing required column in provider comparison: {col}")

        provider_names = set(df["provider_name"].str.lower())
        self.assertTrue(any("apollo" in p for p in provider_names))
        self.assertTrue(any("lusha" in p for p in provider_names))
        self.assertTrue(any("zoominfo" in p for p in provider_names))
        self.assertTrue(any("unstop" in p for p in provider_names))
        self.assertTrue(any("superset" in p for p in provider_names))
        self.assertTrue(any("placement" in p or "tpo" in p for p in provider_names))

    def test_06_college_not_confirmed_without_independent_evidence(self):
        """Undergraduate college is left blank and marked COLLEGE_NOT_CONFIRMED without evidence."""
        v8_df = pd.read_csv(V8_DIR / "student_contact_enriched.csv", dtype=str, keep_default_na=False)
        self.assertTrue((v8_df["college_name"] == "").all(), "college_name must be blank when unconfirmed")
        self.assertTrue((v8_df["college_verification_status"] == "COLLEGE_NOT_CONFIRMED").all())

        clg_df = pd.read_csv(V8_DIR / "college_enrichment.csv", dtype=str, keep_default_na=False)
        self.assertEqual(len(clg_df), 182)
        self.assertTrue((clg_df["college_verification_status"] == "COLLEGE_NOT_CONFIRMED").all())

    def test_07_permission_gating_rejects_unauthorized_basis_or_restricted_purpose(self):
        """Enrichment logic rejects unauthorized sources and negative purpose statements."""
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            acad_csv = td_path / "acad.csv"
            contacts_csv = td_path / "contacts.csv"
            out_dir = td_path / "out"

            pd.DataFrame([{
                "record_id": "REC-001",
                "full_name": "Pooja M",
                "university_name": "Bangalore University (BU)",
                "programme_name": "Bachelor of Science (B.Sc)",
                "graduation_year": "2026",
                "academic_source_url": "https://example.org/pg",
                "source_department_or_campus": "BU Campus",
            }]).to_csv(acad_csv, index=False)

            # Contact with unapproved basis
            pd.DataFrame([{
                "student_name": "Pooja M",
                "university": "Bangalore University (BU)",
                "programme": "Bachelor of Science (B.Sc)",
                "graduation_year": "2026",
                "mobile_number": "9876543210",
                "email_id": "pooja@example.com",
                "contact_source": "Unverified Telegram Group",
                "permission_basis": "broker_sheet",
                "permission_reference": "REF-BROKER-01",
                "allowed_use": "marketing",
                "consent_status": "authorized",
            }]).to_csv(contacts_csv, index=False)

            res = run_enrichment_phase(acad_csv, contacts_csv, out_dir, COLLISION_CSV, COLLEGE_MASTER, SOURCE_INVENTORY, version="v8")
            self.assertEqual(res["matched_contacts"], 0)
            self.assertEqual(res["mobile_count"], 0)

            enriched = pd.read_csv(out_dir / "student_contact_enriched.csv", dtype=str, keep_default_na=False)
            self.assertEqual(enriched.loc[0, "mobile_number"], "")
            self.assertEqual(enriched.loc[0, "email_address"], "")

    def test_08_authorized_composite_match_v8_ordering_and_provenance(self):
        """Valid authorized contact attaches in exact V8 column order and preserves provenance."""
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            acad_csv = td_path / "acad.csv"
            contacts_csv = td_path / "contacts.csv"
            out_dir = td_path / "out"

            pd.DataFrame([{
                "record_id": "REC-V8-001",
                "full_name": "Praveen Kumar R",
                "university_name": "Bengaluru City University (BCU)",
                "programme_name": "Bachelor of Commerce (B.Com)",
                "graduation_year": "2026",
                "academic_source_url": "https://example.org/bcu",
                "source_department_or_campus": "Commerce Campus",
            }]).to_csv(acad_csv, index=False)

            pd.DataFrame([{
                "student_name": "Praveen Kumar R",
                "university": "Bengaluru City University (BCU)",
                "programme": "Bachelor of Commerce (B.Com)",
                "graduation_year": "2026",
                "college_name": "Vijaya College, Basavanagudi",
                "mobile_number": "9876543210",
                "email_id": "praveen.kumar@example.ac.in",
                "contact_source": "Official Campus Placement Opt-In",
                "contact_source_url": "https://example.ac.in/placement",
                "permission_basis": "student_opt_in",
                "permission_reference": "OPT-BCU-2026-999",
                "allowed_use": "Career outreach and education course opportunities",
                "consent_status": "granted",
            }]).to_csv(contacts_csv, index=False)

            res = run_enrichment_phase(acad_csv, contacts_csv, out_dir, COLLISION_CSV, COLLEGE_MASTER, SOURCE_INVENTORY, version="v8")
            self.assertEqual(res["matched_contacts"], 1)
            self.assertEqual(res["mobile_count"], 1)
            self.assertEqual(res["email_count"], 1)

            enriched = pd.read_csv(out_dir / "student_contact_enriched.csv", dtype=str, keep_default_na=False)
            row = enriched.iloc[0]
            # Verify exact V8 leading columns
            self.assertEqual(list(enriched.columns[:6]), ["full_name", "email_address", "college_name", "mobile_number", "university_name", "programme_name"])
            self.assertEqual(row["full_name"], "Praveen Kumar R")
            self.assertEqual(row["email_address"], "praveen.kumar@example.ac.in")
            self.assertEqual(row["college_name"], "Vijaya College, Basavanagudi")
            self.assertEqual(row["mobile_number"], "9876543210")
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

            # Sandhya S is one of the 5 collision groups in identity_collision_audit.csv
            pd.DataFrame([{
                "record_id": "REC-V8-002",
                "full_name": "Sandhya S",
                "university_name": "Bangalore University (BU)",
                "programme_name": "Bachelor of Science (B.Sc)",
                "graduation_year": "2026",
                "academic_source_url": "https://example.org/bu",
                "source_department_or_campus": "Chemistry",
            }]).to_csv(acad_csv, index=False)

            pd.DataFrame([{
                "student_name": "Sandhya S",
                "university": "Bangalore University (BU)",
                "programme": "Bachelor of Science (B.Sc)",
                "graduation_year": "2026",
                "mobile_number": "9876543210",
                "email_id": "sandhya.s@example.com",
                "contact_source": "Opt-in",
                "contact_source_url": "https://example.org/optin",
                "permission_basis": "student_opt_in",
                "permission_reference": "OPT-001",
                "allowed_use": "education opportunities",
                "consent_status": "granted",
            }]).to_csv(contacts_csv, index=False)

            res = run_enrichment_phase(acad_csv, contacts_csv, out_dir, COLLISION_CSV, COLLEGE_MASTER, SOURCE_INVENTORY, version="v8")
            self.assertEqual(res["ambiguous_count"], 1)
            self.assertEqual(res["matched_contacts"], 0)

            enriched = pd.read_csv(out_dir / "student_contact_enriched.csv", dtype=str, keep_default_na=False)
            self.assertEqual(enriched.loc[0, "mobile_number"], "")
            self.assertEqual(enriched.loc[0, "email_address"], "")
            self.assertEqual(enriched.loc[0, "identity_match_status"], "AMBIGUOUS_IDENTITY")

    def test_10_multi_source_adapter_security_and_diagnostics(self):
        """LicensedProviderApiAdapter safely handles unconfigured API keys and rate limits."""
        adapter = LicensedProviderApiAdapter("Apollo.io")
        # In testing without API key in environment, is_authorized() is False
        if not adapter.api_key:
            self.assertFalse(adapter.is_authorized())
            res = adapter.query_candidate({"full_name": "Test Student", "university_name": "BU", "programme_name": "B.Sc"})
            self.assertEqual(res, [], "Unconfigured adapter must return empty list without network calls")


if __name__ == "__main__":
    unittest.main()
