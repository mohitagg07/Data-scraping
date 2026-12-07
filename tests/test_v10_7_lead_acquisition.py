"""Unit and Integration Tests for V10.7 Production Readiness & Lead Acquisition.

Separates and verifies:
1. [SIMULATED SUITE] Simulated delivery tests (mocked SMTP/SMS), mock provider rejection,
   dev-mode OTP qualification barring, and DOM node safety.
2. [LIVE PRODUCTION SUITE] Real provider integration inspection against actual .env credentials,
   ensuring zero false positive dispatches when unconfigured.
3. [REGISTRATION & VERIFICATION SUITE] 5-field persistence with omitted optional fields,
   duplicate submission handling, email verification token redemption, SMS OTP verification,
   and DOM security (no innerHTML, no hardcoded fake institutions or courses).
4. [COMPLIANCE & INTEGRITY SUITE] DPDP consent enforcement, opt-out suppression,
   preservation of college name/passing year without guessing, and prevention of
   unrelated candidate attachment (no name-only matching or first-candidate fallback).
5. [DELIVERABLE SUITE] Exact 5-column CSV output (name,email,mobile_number,college_name,passing_year).
"""
from __future__ import annotations

import csv
import io
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

import lead_acquisition.app as app_module
from lead_acquisition.app import app
import lead_acquisition.contact_verification as cv_module
from v10_7_engine.lead_acquisition import LeadAcquisitionEngineV10_7, CLIENT_COLUMNS


class TestV10_7RegistrationAndVerification(unittest.TestCase):
    """[REGISTRATION & VERIFICATION SUITE] Tests 5-field persistence, duplicate handling, and verification flows."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.mkdtemp()
        self.test_db_path = Path(self.temp_dir) / "test_reg.db"

        self.orig_app_db = app_module.DB_PATH
        self.orig_cv_db = cv_module.DB_PATH
        app_module.DB_PATH = self.test_db_path
        cv_module.DB_PATH = self.test_db_path

        cv_module.EMAIL_TOKENS.clear()
        cv_module.PHONE_OTPS.clear()
        app_module.IP_REGISTRATION_TIMESTAMPS.clear()
        app_module.init_db()
        cv_module._get_token_db_connection()

        self.client = TestClient(app)

    def tearDown(self) -> None:
        app_module.DB_PATH = self.orig_app_db
        cv_module.DB_PATH = self.orig_cv_db
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_reg_01_backend_persists_required_five_fields_with_omitted_optionals(self) -> None:
        """Requirement 3 & 4: Optional fields omitted/null; backend persists name, email, mobile, college, passing year."""
        payload = {
            "full_name": "Siddharth Rao",
            "college_name": "BMS College of Engineering",
            "graduation_year": "2026",
            "email": "siddharth.rao@example.org",
            "mobile_number": "9845123456",
            "email_consent": True,
            "phone_consent": True,
            "campaign_id": "CAMP_STUDENT_DIRECT"
            # university and course are omitted
        }
        resp = self.client.post("/api/register", json=payload)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "success")
        lead_id = data["lead_id"]

        # Inspect database directly
        conn = sqlite3.connect(self.test_db_path)
        conn.row_factory = sqlite3.Row
        row = conn.execute("SELECT * FROM leads WHERE lead_id = ?", (lead_id,)).fetchone()
        conn.close()

        self.assertIsNotNone(row)
        self.assertEqual(row["full_name"], "Siddharth Rao")
        self.assertEqual(row["email"], "siddharth.rao@example.org")
        self.assertEqual(row["mobile_number"], "+919845123456")
        self.assertEqual(row["college_name"], "BMS College of Engineering")
        self.assertEqual(row["graduation_year"], "2026")

        # Confirm no hardcoded fake values exist
        self.assertNotEqual(row["university"], "Affiliated Institution")
        self.assertNotEqual(row["course"], "Undergraduate Course")
        self.assertEqual(row["university"], "")
        self.assertEqual(row["course"], "")

    def test_reg_02_duplicate_submission_handling(self) -> None:
        """Requirement 2: Prevent duplicate registrations; existing record updated and returns same lead ID."""
        payload = {
            "full_name": "Kavita Nair",
            "college_name": "Mount Carmel College",
            "graduation_year": "2025",
            "email": "kavita.nair@example.org",
            "mobile_number": "9845987654",
            "email_consent": True,
            "phone_consent": True,
            "campaign_id": "CAMP_STUDENT_DIRECT"
        }
        # First submission
        resp1 = self.client.post("/api/register", json=payload)
        self.assertEqual(resp1.status_code, 200)
        lead_id_1 = resp1.json()["lead_id"]

        # Second submission (duplicate)
        resp2 = self.client.post("/api/register", json=payload)
        self.assertEqual(resp2.status_code, 200)
        data2 = resp2.json()
        self.assertEqual(data2["status"], "already_registered")
        self.assertEqual(data2["lead_id"], lead_id_1, "Duplicate must return existing lead ID, not create a new lead!")

        # Verify exactly one lead row exists in database
        conn = sqlite3.connect(self.test_db_path)
        count = conn.execute("SELECT count(*) FROM leads WHERE lower(email) = ?", ("kavita.nair@example.org",)).fetchone()[0]
        conn.close()
        self.assertEqual(count, 1)

    def test_reg_03_email_verification_token_redemption(self) -> None:
        """Requirement 5 & 9: Real email verification link updates email_verification_status."""
        lead_id = "LEAD-EM-001"
        test_email = "verify.me@student.ac.in"

        conn = sqlite3.connect(self.test_db_path)
        with conn:
            conn.execute("""
                INSERT INTO leads (
                    lead_id, full_name, university, college_name, course,
                    graduation_year, email, email_verification_status, mobile_number,
                    phone_verification_status, email_consent, phone_or_messaging_consent,
                    consent_timestamp, consent_text_version, campaign_id, source_type,
                    source_reference, permission_basis, purpose, opt_out_status, created_at
                ) VALUES (
                    ?, 'Student One', '', 'Good College', '', '2026', ?,
                    'pending_verification', '+919845110022', 'pending_verification',
                    'granted', 'granted', '2026-10-31T10:00:00Z', 'V2', 'CAMP_DIRECT',
                    'web', 'ref', 'opt_in', 'education', 'active', '2026-10-31T10:00:00Z'
                )
            """, (lead_id, test_email))
        conn.close()

        # Issue token and redeem
        token = cv_module.issue_email_verification_token(lead_id, test_email)
        resp = self.client.get(f"/verify-email?token={token}")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("Email Verified Successfully", resp.text)

        # Check DB status
        conn = sqlite3.connect(self.test_db_path)
        status = conn.execute("SELECT email_verification_status FROM leads WHERE lead_id = ?", (lead_id,)).fetchone()[0]
        conn.close()
        self.assertEqual(status, "verified_token_confirmed")

    def test_reg_04_sms_otp_verification_flow(self) -> None:
        """Requirement 5 & 9: Real phone OTP verification updates phone_verification_status."""
        lead_id = "LEAD-PH-001"
        test_phone = "9845223344"

        conn = sqlite3.connect(self.test_db_path)
        with conn:
            conn.execute("""
                INSERT INTO leads (
                    lead_id, full_name, university, college_name, course,
                    graduation_year, email, email_verification_status, mobile_number,
                    phone_verification_status, email_consent, phone_or_messaging_consent,
                    consent_timestamp, consent_text_version, campaign_id, source_type,
                    source_reference, permission_basis, purpose, opt_out_status, created_at
                ) VALUES (
                    ?, 'Student Two', '', 'Best College', '', '2026', 'student.two@ac.in',
                    'pending_verification', ?, 'pending_verification',
                    'granted', 'granted', '2026-10-31T10:00:00Z', 'V2', 'CAMP_DIRECT',
                    'web', 'ref', 'opt_in', 'education', 'active', '2026-10-31T10:00:00Z'
                )
            """, (lead_id, f"+91{test_phone}"))
        conn.close()

        otp = cv_module.issue_phone_otp(lead_id, test_phone)
        resp = self.client.post("/api/verify-otp", json={"lead_id": lead_id, "otp": otp})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "success")

        # Check DB status
        conn = sqlite3.connect(self.test_db_path)
        status = conn.execute("SELECT phone_verification_status FROM leads WHERE lead_id = ?", (lead_id,)).fetchone()[0]
        conn.close()
        self.assertEqual(status, "verified_otp_confirmed")

    def test_reg_05_html_form_no_inner_html_and_no_fake_values(self) -> None:
        """Requirement 1, 2, 3: Form template has no innerHTML, no fake institutions/courses, and disables button."""
        form_file = Path(__file__).resolve().parent.parent / "output" / "v10_7" / "student_registration_form.html"
        self.assertTrue(form_file.exists())
        html = form_file.read_text(encoding="utf-8")

        # 1. No dynamic innerHTML concatenation
        self.assertNotIn("innerHTML", html, "Must not use innerHTML; must use textContent and safe DOM nodes!")

        # 2. No hardcoded fake values
        self.assertNotIn("Affiliated Institution", html, "Must not hardcode fake institution strings!")
        self.assertNotIn("Undergraduate Course", html, "Must not hardcode fake course strings!")

        # 3. Submit button disabled on success
        self.assertIn("btn.disabled = true;", html)
        self.assertIn("Submitted (Lead ID:", html)


class TestV10_7SimulatedProviders(unittest.TestCase):
    """[SIMULATED PROVIDER SUITE] Tests simulated delivery workflows and strict exclusion of mocks."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.mkdtemp()
        self.test_db_path = Path(self.temp_dir) / "test_sim.db"

        self.orig_app_db = app_module.DB_PATH
        self.orig_cv_db = cv_module.DB_PATH
        app_module.DB_PATH = self.test_db_path
        cv_module.DB_PATH = self.test_db_path

        cv_module.EMAIL_TOKENS.clear()
        cv_module.PHONE_OTPS.clear()
        app_module.init_db()
        cv_module._get_token_db_connection()

    def tearDown(self) -> None:
        app_module.DB_PATH = self.orig_app_db
        cv_module.DB_PATH = self.orig_cv_db
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_sim_01_simulated_delivery_flow_with_mocks(self) -> None:
        """[SIMULATION] Test protocol dispatch and token redemption using mock SMTP & SMS gateway."""
        lead_id = "LEAD-SIM-001"
        test_email = "student.sim@mycollege.edu.in"
        test_phone = "9845334455"

        with patch("smtplib.SMTP") as mock_smtp, patch("urllib.request.urlopen") as mock_urlopen:
            mock_smtp_inst = MagicMock()
            mock_smtp.return_value.__enter__.return_value = mock_smtp_inst

            mock_resp = MagicMock()
            mock_resp.status = 200
            mock_urlopen.return_value.__enter__.return_value = mock_resp

            # Set simulated provider credentials
            os.environ["SMTP_HOST"] = "smtp.sendgrid.net"
            os.environ["SMTP_USER"] = "apikey"
            os.environ["SMTP_PASS"] = "SG.sim_key"
            os.environ["SMS_GATEWAY_URL"] = "https://api.sms-gateway.com/v1/send"
            os.environ["SMS_API_KEY"] = "sim_sms_key"

            token = cv_module.issue_email_verification_token(lead_id, test_email)
            otp = cv_module.issue_phone_otp(lead_id, test_phone)

            em_log = cv_module.dispatch_email_verification(lead_id, test_email, token)
            ph_log = cv_module.dispatch_phone_otp(lead_id, test_phone, otp)

            self.assertEqual(em_log.execution_mode, "configured_provider")
            self.assertEqual(em_log.result_status, "verification_email_dispatched")
            self.assertEqual(ph_log.execution_mode, "configured_provider")
            self.assertEqual(ph_log.result_status, "otp_dispatched")

            # Redeem tokens
            ok_em, _, _ = cv_module.redeem_email_token(token)
            ok_ph, _ = cv_module.redeem_phone_otp(lead_id, otp)
            self.assertTrue(ok_em)
            self.assertTrue(ok_ph)

            del os.environ["SMTP_HOST"]
            del os.environ["SMTP_USER"]
            del os.environ["SMTP_PASS"]
            del os.environ["SMS_GATEWAY_URL"]
            del os.environ["SMS_API_KEY"]

    def test_sim_02_mock_provider_name_strictly_rejected_for_export(self) -> None:
        """[SIMULATION] Even if execution_mode is configured_provider, mock provider names MUST be rejected."""
        conn = sqlite3.connect(self.test_db_path)
        with conn:
            conn.execute("""
                INSERT INTO leads (
                    lead_id, full_name, university, college_name, course,
                    graduation_year, email, email_verification_status, mobile_number,
                    phone_verification_status, email_consent, phone_or_messaging_consent,
                    consent_timestamp, consent_text_version, campaign_id, source_type,
                    source_reference, permission_basis, purpose, opt_out_status, created_at
                ) VALUES (
                    'LEAD-MOCK-001', 'Anil Kumar', 'Bangalore University (BU)', 'National College',
                    'B.Sc', '2026', 'anil@goodcollege.edu.in', 'verified_token_confirmed', '9845112233',
                    'verified_otp_confirmed', 'granted', 'granted', '2026-10-31T10:00:00Z',
                    'V2', 'CAMP_DIRECT', 'student_opt_in', 'ref1', 'consent', 'education', 'active', '2026-10-31T10:00:00Z'
                )
            """)
            conn.execute("""
                INSERT INTO verifications (
                    audit_id, lead_id, contact_type, contact_value_redacted,
                    verification_check, provider_used, execution_mode, result_status,
                    failure_reason, timestamp
                ) VALUES (
                    'AUD-MOCK-1', 'LEAD-MOCK-001', 'email', 'an***@goodcollege.edu.in',
                    'smtp_dispatch', 'mock_smtp_provider', 'configured_provider',
                    'verification_email_dispatched', '', '2026-10-31T10:00:00Z'
                )
            """)
            conn.execute("""
                INSERT INTO verifications (
                    audit_id, lead_id, contact_type, contact_value_redacted,
                    verification_check, provider_used, execution_mode, result_status,
                    failure_reason, timestamp
                ) VALUES (
                    'AUD-MOCK-2', 'LEAD-MOCK-001', 'mobile', '9845****33',
                    'sms_otp_dispatch', 'dummy_sms_gateway', 'configured_provider',
                    'otp_dispatched', '', '2026-10-31T10:00:00Z'
                )
            """)
        conn.close()

        real_verifs = LeadAcquisitionEngineV10_7.get_real_verification_records(sqlite3.connect(self.test_db_path))
        self.assertFalse(real_verifs["LEAD-MOCK-001"]["email_real_dispatched"])
        self.assertFalse(real_verifs["LEAD-MOCK-001"]["mobile_real_dispatched"])

        lead_dict = {
            "lead_id": "LEAD-MOCK-001",
            "full_name": "Anil Kumar",
            "email": "anil@goodcollege.edu.in",
            "mobile_number": "9845112233",
            "college_name": "National College",
            "graduation_year": "2026",
            "campaign_id": "CAMP_DIRECT",
            "opt_out_status": "active",
            "email_verification_status": "verified_token_confirmed",
            "phone_verification_status": "verified_otp_confirmed",
            "email_consent": "granted",
            "phone_or_messaging_consent": "granted"
        }
        is_ok, reason = LeadAcquisitionEngineV10_7.evaluate_lead_eligibility(
            lead_dict, real_verifs, set(), strict_real_delivery=True
        )
        self.assertFalse(is_ok)
        self.assertEqual(reason, "EMAIL_NOT_DELIVERED_VIA_REAL_SMTP")

    def test_sim_03_static_dev_otp_cannot_qualify_for_production(self) -> None:
        """[SIMULATION] Static bypass OTPs (e.g. 000000, 123456) must revoke qualification."""
        conn = sqlite3.connect(self.test_db_path)
        with conn:
            conn.execute("""
                INSERT INTO verifications (
                    audit_id, lead_id, contact_type, contact_value_redacted,
                    verification_check, provider_used, execution_mode, result_status,
                    failure_reason, timestamp
                ) VALUES (
                    'AUD-DEV-1', 'LEAD-STATIC-001', 'mobile', '9845****99',
                    'sms_otp_dispatch', 'smtp://live.gateway.com', 'configured_provider',
                    'otp_dispatched', '', '2026-10-31T10:00:00Z'
                )
            """)
            conn.execute("""
                INSERT INTO verification_tokens (
                    token_key, lead_id, contact_type, contact_value,
                    code_value, expires_at, attempts, redeemed, created_at
                ) VALUES (
                    'OTP_LEAD-STATIC-001', 'LEAD-STATIC-001', 'mobile', '9845119988',
                    '123456', 9999999999, 1, 1, '2026-10-31T10:00:00Z'
                )
            """)
        conn.close()

        real_verifs = LeadAcquisitionEngineV10_7.get_real_verification_records(sqlite3.connect(self.test_db_path))
        self.assertFalse(real_verifs["LEAD-STATIC-001"]["mobile_real_dispatched"])


class TestV10_7LiveProductionProviders(unittest.TestCase):
    """[ACTUAL LIVE PRODUCTION PROVIDER SUITE] Inspects live provider configuration and dispatches."""

    def test_live_01_verify_production_credentials_state(self) -> None:
        """Requirement 10: Verify whether live production SMS and SMTP providers are configured in active .env."""
        smtp_host = os.environ.get("SMTP_HOST", "").strip()
        smtp_user = os.environ.get("SMTP_USER", "").strip()
        sms_url = os.environ.get("SMS_GATEWAY_URL", "").strip()
        sms_key = os.environ.get("SMS_API_KEY", "").strip()

        has_smtp = bool(smtp_host and smtp_user)
        has_sms = bool(sms_url and sms_key)

        # In current workspace baseline, live production credentials are unconfigured
        if not (has_smtp and has_sms):
            db_path = Path(__file__).resolve().parent.parent / "data" / "leads.db"
            if db_path.exists():
                conn = sqlite3.connect(db_path)
                verifs = LeadAcquisitionEngineV10_7.get_real_verification_records(conn)
                conn.close()
                real_sms_count = sum(1 for v in verifs.values() if v.get("mobile_real_dispatched"))
                real_em_count = sum(1 for v in verifs.values() if v.get("email_real_dispatched"))
                self.assertEqual(real_sms_count, 0, "No real SMS dispatches should exist in unconfigured mode!")
                self.assertEqual(real_em_count, 0, "No real SMTP dispatches should exist in unconfigured mode!")

    def test_live_02_production_export_header_only_when_zero_eligible(self) -> None:
        """Requirement 8: Verify client_leads.csv is strictly header-only when zero production leads qualify."""
        temp_dir = tempfile.mkdtemp()
        try:
            out_csv = Path(temp_dir) / "client_leads.csv"
            db_path = Path(__file__).resolve().parent.parent / "data" / "leads.db"

            results = LeadAcquisitionEngineV10_7.acquire_and_export_leads(
                output_path=out_csv,
                db_file=db_path,
                strict_real_delivery=True
            )
            self.assertEqual(results["eligible_client_leads"], 0)
            self.assertEqual(results["real_sms_dispatch_count"], 0)
            self.assertEqual(results["real_email_dispatch_count"], 0)

            with open(out_csv, encoding="utf-8") as f:
                reader = csv.reader(f)
                header = next(reader)
                self.assertEqual(header, CLIENT_COLUMNS)
                rows = list(reader)
                self.assertEqual(len(rows), 0, "Must be header-only with 0 data rows!")
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)


class TestV10_7SecurityAndCompliance(unittest.TestCase):
    """[COMPLIANCE & INTEGRITY SUITE] DPDP compliance, identity safety, and college/year preservation."""

    def test_comp_01_production_api_never_returns_tokens_or_otps(self) -> None:
        """Requirement 6: Verify API response never exposes tokens or OTPs in production."""
        if "ALLOW_DEV_TOKENS_FOR_TESTS" in os.environ:
            del os.environ["ALLOW_DEV_TOKENS_FOR_TESTS"]

        client = TestClient(app)
        payload = {
            "full_name": "Deepa Murthy",
            "college_name": "Government Arts College",
            "graduation_year": "2026",
            "email": "deepa.m@gmail.com",
            "mobile_number": "9845112233",
            "email_consent": True,
            "phone_consent": True,
            "campaign_id": "CAMP_DIRECT"
        }
        resp = client.post("/api/register", json=payload)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertNotIn("dev_phone_otp", data, "Never return OTP in production response!")
        self.assertNotIn("dev_email_token", data, "Never return email verification token in production response!")

    def test_comp_02_admin_key_security_enforcement(self) -> None:
        """Verify /admin/* endpoints strictly require ADMIN_API_KEY from env."""
        client = TestClient(app)
        os.environ["ADMIN_API_KEY"] = "prod_secret_admin_key_2026"

        bad_resp = client.get("/admin/leads", headers={"X-Admin-API-Key": "wrong"})
        self.assertEqual(bad_resp.status_code, 401)

        ok_resp = client.get("/admin/leads", headers={"X-Admin-API-Key": "prod_secret_admin_key_2026"})
        self.assertEqual(ok_resp.status_code, 200)

    def test_comp_03_college_and_year_preservation_no_guessing(self) -> None:
        """Requirement 4: Preserve college name and passing year; reject missing info instead of guessing."""
        # Missing college
        p_missing_col = LeadAcquisitionEngineV10_7.classify_college_provenance("")
        self.assertEqual(p_missing_col, "MISSING")

        p_missing_yr = LeadAcquisitionEngineV10_7.classify_passing_year_provenance("")
        self.assertEqual(p_missing_yr, "MISSING")

        # Official match
        p_off = LeadAcquisitionEngineV10_7.classify_college_provenance("B.N.M Degree College")
        self.assertEqual(p_off, "OFFICIAL_COLLEGE_AFFILIATION_MATCH")

        # Student self-reported
        p_self = LeadAcquisitionEngineV10_7.classify_college_provenance("Unregistered Private Academy")
        self.assertEqual(p_self, "STUDENT_SELF_REPORTED")

        # Passing year confirmed vs self-reported
        p_gaz = LeadAcquisitionEngineV10_7.classify_passing_year_provenance("2026", gazette_year="2026")
        self.assertEqual(p_gaz, "INSTITUTION_MERIT_GAZETTE_CONFIRMED")

        p_self_yr = LeadAcquisitionEngineV10_7.classify_passing_year_provenance("2026", gazette_year=None)
        self.assertEqual(p_self_yr, "STUDENT_SELF_REPORTED")

    def test_comp_04_no_name_only_matching_or_first_candidate_fallback(self) -> None:
        """A registration cannot be attached to an unrelated candidate via name-only match or fallback."""
        candidates = [
            {"canonical_candidate_id": "CAND-BU-0001", "full_name": "Ramesh Kumar", "university": "Bangalore University (BU)", "course": "Bachelor of Science (B.Sc)"},
            {"canonical_candidate_id": "CAND-BCU-0002", "full_name": "Ramesh Kumar", "university": "Bengaluru City University (BCU)", "course": "Bachelor of Commerce (B.Com)"},
        ]

        # Case 1: Registration from BU with Arts course -> matches BU by uni, but course differs -> reject!
        reg1 = {"full_name": "Ramesh Kumar", "university": "Bangalore University (BU)", "course": "Bachelor of Arts (B.A)"}
        cand, reason = LeadAcquisitionEngineV10_7.reconcile_registration_with_academic_record(reg1, candidates)
        self.assertIsNone(cand)
        self.assertEqual(reason, "REJECTED_COURSE_MISMATCH_NAME_ONLY")

        # Case 2: Multi-candidate collision with same course across two different colleges -> no first candidate fallback!
        candidates_duplicate_program = [
            {"canonical_candidate_id": "CAND-BU-0010", "full_name": "Priya Sharma", "university": "Bangalore University (BU)", "course": "Bachelor of Commerce (B.Com)"},
            {"canonical_candidate_id": "CAND-BU-0020", "full_name": "Priya Sharma", "university": "Bangalore University (BU)", "course": "Bachelor of Commerce (B.Com)"},
        ]
        reg2 = {"full_name": "Priya Sharma", "university": "Bangalore University (BU)", "course": "Bachelor of Commerce (B.Com)"}
        cand2, reason2 = LeadAcquisitionEngineV10_7.reconcile_registration_with_academic_record(reg2, candidates_duplicate_program)
        self.assertIsNone(cand2)
        self.assertEqual(reason2, "REJECTED_AMBIGUOUS_MULTI_CANDIDATE_NO_FALLBACK")

    def test_comp_05_separate_email_and_phone_consent_required(self) -> None:
        """Both email consent and phone consent must be recorded as granted."""
        real_verifs = {"L-1": {"email_real_dispatched": True, "mobile_real_dispatched": True}}
        lead_no_ph_consent = {
            "lead_id": "L-1", "full_name": "Pooja Hegde", "email": "pooja@gmail.com",
            "mobile_number": "9845112233", "college_name": "St. Joseph College", "graduation_year": "2026",
            "campaign_id": "CAMP_DIRECT", "opt_out_status": "active",
            "email_verification_status": "verified_token_confirmed", "phone_verification_status": "verified_otp_confirmed",
            "email_consent": "granted", "phone_or_messaging_consent": "not_granted"
        }
        is_ok, reason = LeadAcquisitionEngineV10_7.evaluate_lead_eligibility(lead_no_ph_consent, real_verifs, set())
        self.assertFalse(is_ok)
        self.assertEqual(reason, "NO_PHONE_CONSENT")

    def test_comp_06_opted_out_records_excluded(self) -> None:
        """Requirement 7: Opted-out records must be strictly excluded from export."""
        real_verifs = {"L-OPT": {"email_real_dispatched": True, "mobile_real_dispatched": True}}
        lead = {
            "lead_id": "L-OPT", "full_name": "Student A", "email": "stud.a@gmail.com",
            "mobile_number": "9845112233", "college_name": "St. Joseph College", "graduation_year": "2026",
            "campaign_id": "CAMP_DIRECT", "opt_out_status": "opted_out",
            "email_verification_status": "verified_token_confirmed", "phone_verification_status": "verified_otp_confirmed",
            "email_consent": "granted", "phone_or_messaging_consent": "granted"
        }
        is_ok, reason = LeadAcquisitionEngineV10_7.evaluate_lead_eligibility(lead, real_verifs, set())
        self.assertFalse(is_ok)
        self.assertEqual(reason, "EXCLUDED_OPTED_OUT")


if __name__ == "__main__":
    unittest.main()
