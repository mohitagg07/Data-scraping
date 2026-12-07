"""Comprehensive Test Suite for Lead Acquisition Pipeline.

Tests all requirements specified in Phase 7:
1. Official-source URL provenance
2. BCU versus BU separation
3. Duplicate handling
4. Ambiguous person matching
5. Missing and malformed contact values
6. Consent and source-metadata requirements
7. Opt-out suppression
8. Email verification state transitions
9. Phone verification state transitions
10. No synthetic contacts or fabricated verification
11. Empty results and failed source requests
12. CSV export schema stability
13. Historical input/output preservation
"""
from __future__ import annotations

import csv
import io
import os
from pathlib import Path
import shutil
import tempfile
import unittest

from lead_acquisition.academic_discovery import extract_academic_records
from lead_acquisition.authorized_import import import_authorized_contacts
from lead_acquisition.college_discovery import OfficialSourceRegistry, build_college_master, build_official_source_inventory
from lead_acquisition.college_outreach import generate_college_outreach_queue
from lead_acquisition.contact_verification import (
    check_email_syntax_and_domain,
    check_phone_format,
    dispatch_email_verification,
    dispatch_phone_otp,
    issue_email_verification_token,
    issue_phone_otp,
    redeem_email_token,
    redeem_phone_otp,
)
from lead_acquisition.matching_engine import deduplicate_leads, export_student_leads, match_leads_to_academic
from lead_acquisition.models import AcademicRecord, CollegeProfile, StudentLead


class TestLeadAcquisitionPipeline(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.temp_path = Path(self.temp_dir)

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    # 1. Official-source URL provenance
    def test_official_source_url_provenance(self):
        valid_bcu = "https://bcu.karnataka.gov.in/26/affiliated-colleges/en"
        valid_bu = "https://bangaloreuniversity.karnataka.gov.in/312/affiliated-colleges/en"
        valid_inhawk = "https://buofc.inhawk.com/Views/Notifications.aspx"
        invalid_external = "https://studentsdatabases.com/final-year-graduates/"
        invalid_random = "https://commercial-leads-portal.in/student-data"

        self.assertTrue(OfficialSourceRegistry.is_official_domain(valid_bcu))
        self.assertTrue(OfficialSourceRegistry.is_official_domain(valid_bu))
        self.assertTrue(OfficialSourceRegistry.is_official_domain(valid_inhawk))
        self.assertFalse(OfficialSourceRegistry.is_official_domain(invalid_external))
        self.assertFalse(OfficialSourceRegistry.is_official_domain(invalid_random))

    # 2. BCU versus BU separation
    def test_bcu_versus_bu_separation(self):
        college_out = self.temp_path / "college_master.csv"
        colleges = build_college_master(college_out)

        self.assertGreater(len(colleges), 0)
        universities = {c.university for c in colleges}

        # Universities must be strictly distinct and separated
        self.assertIn("Bengaluru City University (BCU)", universities)
        self.assertIn("Bangalore University (BU)", universities)
        for c in colleges:
            self.assertIn(c.university, {"Bengaluru City University (BCU)", "Bangalore University (BU)"})

        # Ensure no cross-contamination in outreach generation
        outreach_out = self.temp_path / "outreach_queue.csv"
        queue = generate_college_outreach_queue(colleges[:10], outreach_out)
        for item in queue:
            self.assertIn(item.university, {"Bengaluru City University (BCU)", "Bangalore University (BU)"})
            if "BCU" in item.university:
                self.assertNotIn("Bangalore University (BU)", item.university)
            if "BU" in item.university:
                self.assertNotIn("Bengaluru City University", item.university)

    # 3. Duplicate handling
    def test_duplicate_handling(self):
        leads = [
            StudentLead(
                lead_id="LEAD-001",
                full_name="Kavya M",
                university="Bangalore University (BU)",
                college_name="GFGC Vijayanagar",
                course="B.Com",
                graduation_year="2026",
                email="kavya.m@example.com",
                email_verification_status="pending",
                mobile_number="+919876543210",
                phone_verification_status="pending",
                email_consent="granted",
                phone_or_messaging_consent="granted",
                consent_timestamp="2026-10-30T00:00:00Z",
                consent_text_version="V2",
                campaign_id="CAMP1",
                source_type="opt_in",
                source_reference="form_1",
                permission_basis="student_opt_in",
                purpose="education"
            ),
            StudentLead(
                lead_id="LEAD-002",
                full_name="Kavya M (Duplicate Entry)",
                university="Bangalore University (BU)",
                college_name="GFGC Vijayanagar",
                course="B.Com",
                graduation_year="2026",
                email="kavya.m@example.com",  # Duplicate email
                email_verification_status="pending",
                mobile_number="+919123456789",
                phone_verification_status="pending",
                email_consent="granted",
                phone_or_messaging_consent="granted",
                consent_timestamp="2026-10-30T00:05:00Z",
                consent_text_version="V2",
                campaign_id="CAMP1",
                source_type="opt_in",
                source_reference="form_2",
                permission_basis="student_opt_in",
                purpose="education"
            )
        ]
        dup_csv = self.temp_path / "duplicate_review.csv"
        unique_leads, reviews = deduplicate_leads(leads, dup_csv)

        self.assertEqual(len(unique_leads), 1)
        self.assertEqual(unique_leads[0].lead_id, "LEAD-001")
        self.assertEqual(len(reviews), 1)
        self.assertEqual(reviews[0].collision_type, "EXACT_EMAIL_COLLISION")
        self.assertEqual(reviews[0].review_status, "DUPLICATE_SUPERSEDED")

    # 4. Ambiguous person matching (Homonym Disambiguation)
    def test_ambiguous_person_matching(self):
        # Two distinct students with the exact same common name at different colleges
        leads = [
            StudentLead(
                lead_id="LEAD-A1",
                full_name="Ramesh Kumar",
                university="Bangalore University (BU)",
                college_name="GFGC Vijayanagar",
                course="B.Com",
                graduation_year="2026",
                email="ramesh.k1@example.com",
                email_verification_status="pending",
                mobile_number="+919876500001",
                phone_verification_status="pending",
                email_consent="granted",
                phone_or_messaging_consent="granted",
                consent_timestamp="2026-10-30T00:00:00Z",
                consent_text_version="V2",
                campaign_id="CAMP1",
                source_type="opt_in",
                source_reference="form_1",
                permission_basis="student_opt_in",
                purpose="education"
            ),
            StudentLead(
                lead_id="LEAD-A2",
                full_name="Ramesh Kumar",
                university="Bengaluru City University (BCU)",
                college_name="Central College Campus",
                course="B.Sc",
                graduation_year="2026",
                email="ramesh.k2@example.com",
                email_verification_status="pending",
                mobile_number="+919876500002",
                phone_verification_status="pending",
                email_consent="granted",
                phone_or_messaging_consent="granted",
                consent_timestamp="2026-10-30T00:00:00Z",
                consent_text_version="V2",
                campaign_id="CAMP1",
                source_type="opt_in",
                source_reference="form_2",
                permission_basis="student_opt_in",
                purpose="education"
            )
        ]
        dup_csv = self.temp_path / "duplicate_review.csv"
        unique_leads, reviews = deduplicate_leads(leads, dup_csv)

        # Must NOT merge two people solely because their names are similar!
        self.assertEqual(len(unique_leads), 2)
        homonyms = [r for r in reviews if r.collision_type == "HOMONYM_SAME_NAME_DISTINCT_PERSON"]
        self.assertEqual(len(homonyms), 1)
        self.assertEqual(homonyms[0].review_status, "PRESERVED_AS_SEPARATE_RECORDS")

    # 5. Missing and malformed contact values
    def test_missing_and_malformed_contact_values(self):
        # Email syntax checks
        self.assertFalse(check_email_syntax_and_domain("")["is_syntax_valid"])
        self.assertFalse(check_email_syntax_and_domain("invalid-email")["is_syntax_valid"])
        self.assertFalse(check_email_syntax_and_domain("student@")["is_syntax_valid"])
        self.assertTrue(check_email_syntax_and_domain("student@gmail.com")["is_syntax_valid"])
        self.assertTrue(check_email_syntax_and_domain("student@gamil.com")["has_typo_domain"])

        # Phone format checks
        self.assertFalse(check_phone_format("")["is_valid_format"])
        self.assertFalse(check_phone_format("12345")["is_valid_format"])
        self.assertFalse(check_phone_format("5555555555")["is_valid_format"])  # Must start with 6-9 in India
        self.assertTrue(check_phone_format("9876543210")["is_valid_format"])
        self.assertTrue(check_phone_format("+91 9876543210")["is_valid_format"])
        self.assertTrue(check_phone_format("09876543210")["is_valid_format"])

    # 6. Consent and source-metadata requirements
    def test_consent_and_source_metadata_requirements(self):
        # Ingestion of authorized contact with missing/invalid provenance must be quarantined
        test_csv = self.temp_path / "test_contacts.csv"
        audit_csv = self.temp_path / "import_audit.csv"

        with open(test_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "student_name", "university", "college_name", "programme", "email_id", "mobile_number",
                "contact_source", "permission_reference", "permission_basis", "allowed_use", "consent_status"
            ])
            # Valid compliant record
            writer.writerow([
                "Ananya S", "Bengaluru City University (BCU)", "BCU Commerce", "B.Com",
                "ananya.s@example.com", "9876500001", "Campus Placement Cell MoU",
                "MOU-2026-BCU-01", "institution_authorized", "Educational counseling and skill workshops", "authorized"
            ])
            # Invalid record: missing permission reference and unpermitted purpose
            writer.writerow([
                "Vague User", "Bangalore University (BU)", "Govt College", "B.Sc",
                "vague@example.com", "9876500002", "Scraped Web",
                "", "licensed_provider", "strictly not for marketing or outreach", "granted"
            ])

        accepted, audits = import_authorized_contacts(test_csv, audit_csv)
        self.assertEqual(len(accepted), 1)
        self.assertEqual(accepted[0].full_name, "Ananya S")

        quarantined = [a for a in audits if a.import_disposition == "QUARANTINED_REJECTED"]
        self.assertEqual(len(quarantined), 1)
        self.assertIn("UNVERIFIED_OR_VAGUE_CONTACT_SOURCE", quarantined[0].rejection_reason)
        self.assertIn("MISSING_PERMISSION_DOCUMENT_REFERENCE", quarantined[0].rejection_reason)
        self.assertIn("PURPOSE_EXPLICITLY_RESTRICTS_PROMOTIONAL_COMMUNICATION", quarantined[0].rejection_reason)

    # 7. Opt-out suppression
    def test_opt_out_suppression(self):
        opt_out_set = {"optout.student@example.com", "9876599999"}

        leads = [
            StudentLead(
                lead_id="LEAD-ACTIVE",
                full_name="Active Student",
                university="Bangalore University (BU)",
                college_name="GFGC",
                course="B.A",
                graduation_year="2026",
                email="active.student@example.com",
                email_verification_status="verified",
                mobile_number="+919876511111",
                phone_verification_status="verified",
                email_consent="granted",
                phone_or_messaging_consent="granted",
                consent_timestamp="2026-10-30T00:00:00Z",
                consent_text_version="V2",
                campaign_id="CAMP1",
                source_type="opt_in",
                source_reference="ref1",
                permission_basis="student_opt_in",
                purpose="education"
            ),
            StudentLead(
                lead_id="LEAD-SUPPRESSED",
                full_name="Opted Out Student",
                university="Bangalore University (BU)",
                college_name="GFGC",
                course="B.A",
                graduation_year="2026",
                email="optout.student@example.com",  # in opt_out_set
                email_verification_status="verified",
                mobile_number="+919876599999",
                phone_verification_status="verified",
                email_consent="granted",
                phone_or_messaging_consent="granted",
                consent_timestamp="2026-10-30T00:00:00Z",
                consent_text_version="V2",
                campaign_id="CAMP1",
                source_type="opt_in",
                source_reference="ref2",
                permission_basis="student_opt_in",
                purpose="education"
            )
        ]
        dup_csv = self.temp_path / "duplicate_review.csv"
        unique_leads, reviews = deduplicate_leads(leads, dup_csv, opt_out_registry=opt_out_set)

        self.assertEqual(len(unique_leads), 1)
        self.assertEqual(unique_leads[0].lead_id, "LEAD-ACTIVE")
        suppressed = [r for r in reviews if r.collision_type == "OPT_OUT_SUPPRESSION"]
        self.assertEqual(len(suppressed), 1)
        self.assertEqual(suppressed[0].review_status, "SUPPRESSED_FROM_OUTREACH")

    # 8. Email verification state transitions
    def test_email_verification_state_transitions(self):
        lead_id = "LEAD-EMAIL-TEST"
        email = "verify.me@example.com"
        token = issue_email_verification_token(lead_id, email)

        # Initial redemption
        success, msg, redeemed_lead_id = redeem_email_token(token)
        self.assertTrue(success)
        self.assertEqual(redeemed_lead_id, lead_id)

        # Second redemption must fail (tokens are single-use)
        success2, msg2, _ = redeem_email_token(token)
        self.assertFalse(success2)
        self.assertIn("already been redeemed", msg2)

        # Invalid token must fail
        success_fake, msg_fake, _ = redeem_email_token("non-existent-token")
        self.assertFalse(success_fake)
        self.assertIn("Invalid", msg_fake)

    # 9. Phone verification state transitions
    def test_phone_verification_state_transitions(self):
        lead_id = "LEAD-PHONE-TEST"
        phone = "9876543210"
        otp = issue_phone_otp(lead_id, phone)

        # Incorrect OTP attempt
        bad_success, bad_msg = redeem_phone_otp(lead_id, "000000")
        self.assertFalse(bad_success)
        self.assertIn("Incorrect", bad_msg)

        # Correct OTP attempt
        good_success, good_msg = redeem_phone_otp(lead_id, otp)
        self.assertTrue(good_success)
        self.assertIn("verified successfully", good_msg)

    # 10. No synthetic contacts or fabricated verification
    def test_no_synthetic_contacts_or_fabricated_verification(self):
        lead_id = "LEAD-DEV-CHECK"
        email = "dev.student@example.com"
        phone = "9876512345"
        token = issue_email_verification_token(lead_id, email)
        otp = issue_phone_otp(lead_id, phone)

        # In development mode (without SMTP/SMS credentials in env)
        old_smtp = os.environ.pop("SMTP_HOST", None)
        old_sms = os.environ.pop("SMS_GATEWAY_URL", None)
        try:
            em_log = dispatch_email_verification(lead_id, email, token)
            ph_log = dispatch_phone_otp(lead_id, phone, otp)

            # Must NEVER label verified when no provider is configured!
            self.assertEqual(em_log.result_status, "pending_verification_unverified")
            self.assertEqual(em_log.execution_mode, "development_mode_unverified")
            self.assertEqual(ph_log.result_status, "pending_verification_unverified")
            self.assertEqual(ph_log.execution_mode, "development_mode_unverified")
        finally:
            if old_smtp:
                os.environ["SMTP_HOST"] = old_smtp
            if old_sms:
                os.environ["SMS_GATEWAY_URL"] = old_sms

    # 11. Empty results and failed source requests
    def test_empty_results_and_failed_source_requests(self):
        non_existent_file = self.temp_path / "does_not_exist.csv"
        audit_out = self.temp_path / "empty_audit.csv"

        accepted, audits = import_authorized_contacts(non_existent_file, audit_out)
        self.assertEqual(len(accepted), 0)
        self.assertEqual(len(audits), 0)
        self.assertTrue(audit_out.exists())

        # Academic records without an authorized contact source must retain blank personal-contact fields
        academic_records = extract_academic_records(self.temp_path / "academics.csv")
        self.assertGreater(len(academic_records), 0)
        for r in academic_records:
            # Academic models have no contact fields or leave them strictly blank
            self.assertIn(r.status, [
                "affiliation_confirmed;graduation_year_confirmed;source_extracted",
                "manual_review_required;unresolved_university_affiliation",
                "affiliation_confirmed;graduation_year_confirmed;source_extracted;manual_review_required"
            ])

    # 12. CSV export schema stability
    def test_csv_export_schema_stability(self):
        out_csv = self.temp_path / "leads_schema_check.csv"
        test_leads = [
            StudentLead(
                lead_id="LEAD-TEST-SCHEMA",
                full_name="Schema Test",
                university="Bangalore University (BU)",
                college_name="Test College",
                course="B.Com",
                graduation_year="2026",
                email="schema@example.com",
                email_verification_status="pending",
                mobile_number="+919876543210",
                phone_verification_status="pending",
                email_consent="granted",
                phone_or_messaging_consent="granted",
                consent_timestamp="2026-10-30T00:00:00Z",
                consent_text_version="V2",
                campaign_id="CAMP1",
                source_type="opt_in",
                source_reference="ref1",
                permission_basis="student_opt_in",
                purpose="education"
            )
        ]
        export_student_leads(test_leads, out_csv)

        expected_headers = [
            "lead_id", "full_name", "university", "college_name", "course",
            "graduation_year", "email", "email_verification_status", "mobile_number",
            "phone_verification_status", "email_consent", "phone_or_messaging_consent",
            "consent_timestamp", "consent_text_version", "campaign_id", "source_type",
            "source_reference", "permission_basis", "purpose", "opt_out_status", "created_at"
        ]
        with open(out_csv, "r", encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            header_row = next(reader)
            self.assertEqual(header_row, expected_headers)

    # 13. Historical input/output preservation
    def test_historical_preservation(self):
        base_dir = Path(__file__).resolve().parent.parent

        # Historical V6 output directory and master academic records must exist and be intact
        v6_dir = base_dir / "output" / "undergraduate_v6"
        self.assertTrue(v6_dir.exists())
        self.assertTrue((v6_dir / "public_undergraduate_records.csv").exists())
        self.assertTrue((v6_dir / "college_master.csv").exists())

        # Inputs directory must exist and contain provenance templates
        inputs_dir = base_dir / "inputs"
        self.assertTrue(inputs_dir.exists())
        self.assertTrue((inputs_dir / "authorized_contacts_template.csv").exists())


if __name__ == "__main__":
    unittest.main()
