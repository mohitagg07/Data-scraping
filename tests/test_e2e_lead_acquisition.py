"""End-to-End Production Readiness & Integration Test Suite.

Tests all 10 core lifecycle operations in isolated development mode:
1. Student registration
2. Consent storage (DPDP notice version, timestamps, channel-specific flags)
3. Email verification lifecycle (token issuance, redemption, state transition)
4. OTP verification lifecycle (OTP generation, redemption, state transition)
5. Opt-out & Section 12 DPDP erasure
6. Duplicate and abuse protection
7. College-specific campaign tracking
8. Lead export & Admin API authentication
9. Unauthorized contact import quarantine
10. Public URL configuration & Localhost exclusion in student-facing QR codes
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

from fastapi.testclient import TestClient

from lead_acquisition.app import app, get_db_connection, init_db
import lead_acquisition.app as app_module
from lead_acquisition.authorized_import import import_authorized_contacts
from lead_acquisition.college_outreach import generate_college_outreach_queue, preview_college_outreach
from lead_acquisition.models import CollegeProfile


class TestLeadAcquisitionEndToEnd(unittest.TestCase):
    def setUp(self):
        # Create an isolated temporary directory and database for tests
        self.temp_dir = tempfile.mkdtemp()
        self.temp_path = Path(self.temp_dir)
        self.test_db_path = self.temp_path / "test_leads.db"

        # Patch app DB_PATH and contact_verification DB_PATH
        self.orig_app_db = app_module.DB_PATH
        app_module.DB_PATH = self.test_db_path

        import lead_acquisition.contact_verification as cv_module
        self.orig_cv_db = cv_module.DB_PATH
        cv_module.DB_PATH = self.test_db_path

        # Clear in-memory token dictionaries
        cv_module.EMAIL_TOKENS.clear()
        cv_module.PHONE_OTPS.clear()
        app_module.IP_REGISTRATION_TIMESTAMPS.clear()

        # Initialize schema in test database
        app_module.init_db()
        cv_module._get_token_db_connection()

        self.client = TestClient(app)
        self.admin_key = "bcu_bu_admin_secret_2026"
        os.environ["ADMIN_API_KEY"] = self.admin_key
        os.environ["ALLOW_DEV_TOKENS_FOR_TESTS"] = "true"

    def tearDown(self):
        # Restore paths
        app_module.DB_PATH = self.orig_app_db
        import lead_acquisition.contact_verification as cv_module
        cv_module.DB_PATH = self.orig_cv_db
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    # 1. Student Registration
    def test_01_student_registration(self):
        payload = {
            "full_name": "Synthetic Test Candidate",
            "university": "Bengaluru City University (BCU)",
            "college_name": "Test Science & Commerce College",
            "course": "Bachelor of Commerce (B.Com)",
            "graduation_year": "2026",
            "email": "synthetic.candidate@testdomain.edu.in",
            "mobile_number": "9876543210",
            "course_interest": "Full-Stack Python & Data Engineering",
            "email_consent": True,
            "phone_consent": True,
            "campaign_id": "CAMP_TEST_E2E"
        }
        resp = self.client.post("/api/register", json=payload)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "success")
        self.assertTrue(data["lead_id"].startswith("LEAD-OPT-"))
        self.assertEqual(data["email_verification_status"], "pending_verification_unverified")
        self.assertEqual(data["phone_verification_status"], "pending_verification_unverified")
        self.assertTrue(len(data["dev_email_token"]) > 10)
        self.assertTrue(len(data["dev_phone_otp"]) == 6)

    # 2. Consent Storage
    def test_02_consent_storage(self):
        payload = {
            "full_name": "Consent Verification Candidate",
            "university": "Bangalore University (BU)",
            "college_name": "GFGC Vijayanagar",
            "course": "Bachelor of Science (B.Sc)",
            "graduation_year": "2026",
            "email": "consent.check@testdomain.edu.in",
            "mobile_number": "9876500001",
            "email_consent": True,
            "phone_consent": False,
            "campaign_id": "CAMP_CONSENT"
        }
        resp = self.client.post("/api/register", json=payload)
        self.assertEqual(resp.status_code, 200)
        lead_id = resp.json()["lead_id"]

        conn = sqlite3.connect(self.test_db_path)
        conn.row_factory = sqlite3.Row
        lead = conn.execute("SELECT * FROM leads WHERE lead_id = ?", (lead_id,)).fetchone()
        conn.close()

        self.assertIsNotNone(lead)
        self.assertEqual(lead["email_consent"], "granted")
        self.assertEqual(lead["phone_or_messaging_consent"], "not_granted")
        self.assertEqual(lead["email_verification_status"], "pending_verification_unverified")
        self.assertEqual(lead["phone_verification_status"], "consent_not_granted")
        self.assertEqual(lead["consent_text_version"], "DPDP_CONSENT_V2_2026_10")
        self.assertTrue("T" in lead["consent_timestamp"])

    # 3. Email Verification Lifecycle
    def test_03_email_verification_lifecycle(self):
        payload = {
            "full_name": "Email Token Test",
            "university": "Bengaluru City University (BCU)",
            "college_name": "Central College",
            "course": "BBA",
            "graduation_year": "2025",
            "email": "email.token@testdomain.edu.in",
            "mobile_number": "9876500002",
            "email_consent": True,
            "phone_consent": True
        }
        reg_resp = self.client.post("/api/register", json=payload)
        lead_id = reg_resp.json()["lead_id"]
        token = reg_resp.json()["dev_email_token"]

        # Call verify-email endpoint
        v_resp = self.client.get(f"/verify-email?token={token}")
        self.assertEqual(v_resp.status_code, 200)
        self.assertIn("Email Verified Successfully", v_resp.text)

        # Check DB status
        conn = sqlite3.connect(self.test_db_path)
        conn.row_factory = sqlite3.Row
        row = conn.execute("SELECT email_verification_status FROM leads WHERE lead_id = ?", (lead_id,)).fetchone()
        conn.close()
        self.assertEqual(row["email_verification_status"], "verified_token_confirmed")

    # 4. OTP Verification Lifecycle
    def test_04_otp_verification_lifecycle(self):
        payload = {
            "full_name": "Phone OTP Test",
            "university": "Bangalore University (BU)",
            "college_name": "National College",
            "course": "BCA",
            "graduation_year": "2026",
            "email": "otp.test@testdomain.edu.in",
            "mobile_number": "9876500003",
            "email_consent": True,
            "phone_consent": True
        }
        reg_resp = self.client.post("/api/register", json=payload)
        lead_id = reg_resp.json()["lead_id"]
        otp = reg_resp.json()["dev_phone_otp"]

        # Test invalid OTP first
        bad_resp = self.client.post("/api/verify-otp", json={"lead_id": lead_id, "otp": "000000"})
        self.assertEqual(bad_resp.status_code, 400)

        # Submit valid OTP
        good_resp = self.client.post("/api/verify-otp", json={"lead_id": lead_id, "otp": otp})
        self.assertEqual(good_resp.status_code, 200)
        self.assertEqual(good_resp.json()["status"], "success")

        # Check DB status
        conn = sqlite3.connect(self.test_db_path)
        conn.row_factory = sqlite3.Row
        row = conn.execute("SELECT phone_verification_status FROM leads WHERE lead_id = ?", (lead_id,)).fetchone()
        conn.close()
        self.assertEqual(row["phone_verification_status"], "verified_otp_confirmed")

    # 5. Opt-Out & DPDP Section 12 Erasure
    def test_05_opt_out_and_erasure(self):
        payload = {
            "full_name": "Opt Out Candidate",
            "university": "Bangalore University (BU)",
            "college_name": "Vijaya College",
            "course": "B.Com",
            "graduation_year": "2026",
            "email": "optout.candidate@testdomain.edu.in",
            "mobile_number": "9876500004",
            "email_consent": True,
            "phone_consent": True
        }
        reg_resp = self.client.post("/api/register", json=payload)
        lead_id = reg_resp.json()["lead_id"]

        # 5A: Opt out
        opt_resp = self.client.post("/api/opt-out", json={"identifier": "optout.candidate@testdomain.edu.in"})
        self.assertEqual(opt_resp.status_code, 200)
        self.assertEqual(opt_resp.json()["status"], "success")

        conn = sqlite3.connect(self.test_db_path)
        conn.row_factory = sqlite3.Row
        row = conn.execute("SELECT opt_out_status FROM leads WHERE lead_id = ?", (lead_id,)).fetchone()
        self.assertEqual(row["opt_out_status"], "opted_out")

        # 5B: Section 12 Data Erasure
        del_resp = self.client.post("/api/delete-lead", json={"identifier": "optout.candidate@testdomain.edu.in"})
        self.assertEqual(del_resp.status_code, 200)

        erased = conn.execute("SELECT full_name, email, mobile_number, opt_out_status FROM leads WHERE lead_id = ?", (lead_id,)).fetchone()
        conn.close()
        self.assertEqual(erased["full_name"], "[DELETED_PER_DPDP_SECTION_12]")
        self.assertEqual(erased["email"], "erased@dpdp.erased")
        self.assertEqual(erased["opt_out_status"], "erased_deleted")

    # 6. Duplicate Handling
    def test_06_duplicate_handling(self):
        payload = {
            "full_name": "Original Name",
            "university": "Bangalore University (BU)",
            "college_name": "Mount Carmel",
            "course": "B.Sc",
            "graduation_year": "2026",
            "email": "duplicate.test@testdomain.edu.in",
            "mobile_number": "9876500005",
            "email_consent": True,
            "phone_consent": True
        }
        first_resp = self.client.post("/api/register", json=payload)
        self.assertEqual(first_resp.status_code, 200)
        lead_id_1 = first_resp.json()["lead_id"]

        # Submit identical email with updated name
        payload["full_name"] = "Updated Name"
        second_resp = self.client.post("/api/register", json=payload)
        self.assertEqual(second_resp.status_code, 200)
        data2 = second_resp.json()
        self.assertEqual(data2["status"], "already_registered")
        self.assertEqual(data2["lead_id"], lead_id_1)

        # Confirm only 1 record exists in DB
        conn = sqlite3.connect(self.test_db_path)
        count = conn.execute("SELECT count(*) FROM leads WHERE lower(email) = 'duplicate.test@testdomain.edu.in'").fetchone()[0]
        conn.close()
        self.assertEqual(count, 1)

    # 7. College-Specific Campaign Tracking
    def test_07_college_campaign_tracking(self):
        payload = {
            "full_name": "Campaign Tracked Student",
            "university": "Bangalore University (BU)",
            "college_name": "B.N.M Degree College",
            "course": "B.Com",
            "graduation_year": "2026",
            "email": "campaign.student@testdomain.edu.in",
            "mobile_number": "9876500006",
            "email_consent": True,
            "phone_consent": True,
            "campaign_id": "CAMP_COLLEGE_A20GAV0020"
        }
        resp = self.client.post("/api/register", json=payload)
        self.assertEqual(resp.status_code, 200)
        lead_id = resp.json()["lead_id"]

        conn = sqlite3.connect(self.test_db_path)
        conn.row_factory = sqlite3.Row
        lead = conn.execute("SELECT college_name, campaign_id FROM leads WHERE lead_id = ?", (lead_id,)).fetchone()
        conn.close()
        self.assertEqual(lead["college_name"], "B.N.M Degree College")
        self.assertEqual(lead["campaign_id"], "CAMP_COLLEGE_A20GAV0020")

    # 8. Lead Export & Admin API Authentication
    def test_08_lead_export_and_admin_auth(self):
        # 8A: Unauthenticated export should return 401
        unauth_resp = self.client.get("/admin/export-csv")
        self.assertEqual(unauth_resp.status_code, 401)

        # 8B: Invalid key returns 401
        bad_key_resp = self.client.get("/admin/export-csv?api_key=wrong_secret")
        self.assertEqual(bad_key_resp.status_code, 401)

        # 8C: Authenticated export returns 200 with CSV
        auth_resp = self.client.get(f"/admin/export-csv?api_key={self.admin_key}")
        self.assertEqual(auth_resp.status_code, 200)
        self.assertIn("text/csv", auth_resp.headers["Content-Type"])

        reader = csv.reader(io.StringIO(auth_resp.text))
        headers = next(reader)
        self.assertEqual(len(headers), 21)
        self.assertIn("lead_id", headers)
        self.assertIn("consent_timestamp", headers)

    # 9. Unauthorized Import Rejection
    def test_09_unauthorized_import_rejection(self):
        raw_csv = self.temp_path / "raw_contacts.csv"
        audit_out = self.temp_path / "import_audit.csv"

        with open(raw_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "student_name", "university", "college_name", "programme",
                "email_id", "mobile_number", "contact_source", "permission_reference",
                "permission_basis", "allowed_use", "consent_status"
            ])
            # Row lacking consent and from vague source
            writer.writerow([
                "Unverified Broker Student", "BU", "Unknown College", "B.Com",
                "broker.student@gmail.com", "9999988888", "telegram broker leak", "",
                "unauthorized", "commercial bulk marketing", "none"
            ])

        accepted, audits = import_authorized_contacts(raw_csv, audit_out)
        self.assertEqual(len(accepted), 0)
        self.assertEqual(len(audits), 1)
        self.assertEqual(audits[0].import_disposition, "QUARANTINED_REJECTED")
        self.assertIn("UNVERIFIED_OR_VAGUE_CONTACT_SOURCE", audits[0].rejection_reason)

    # 10. Public URL Configuration & Non-Localhost QR Codes
    def test_10_public_url_configuration_and_qr(self):
        public_url = "https://admissions.educationinitiative.org.in"
        os.environ["PUBLIC_BASE_URL"] = public_url

        # Test QR generation (default must use public domain, never localhost)
        qr_resp = self.client.get("/qr?college=BNM_Degree_College&campaign=CAMP2026")
        self.assertEqual(qr_resp.status_code, 200)
        self.assertIn("image/svg+xml", qr_resp.headers["Content-Type"])
        # SVG must NOT contain localhost
        self.assertNotIn("127.0.0.1", qr_resp.text)
        self.assertNotIn("localhost", qr_resp.text)

        # Test outreach queue generation with public base URL
        colleges = [
            CollegeProfile(
                university="Bangalore University (BU)",
                college_code="A20GAV0020",
                college_name="B.N.M Degree College",
                college_type="Aided College",
                address="Banashankari 2nd Stage, Bangalore",
                taluk="Bengaluru South",
                district="Bengaluru Urban",
                management_type="Trust",
                aishe_code="C-21201",
                institutional_phone="080-23214000",
                general_email="info@bnm.edu.in",
                official_website="https://bnm.edu.in",
                tpo_contact_page="https://bnm.edu.in/placement",
                programmes_offered="B.Com, B.Sc, BBA",
                academic_year="2025-2026",
                source_url="https://bangaloreuniversity.karnataka.gov.in/uploads/media.pdf",
                source_type="Official PDF",
                record_status="verified_official"
            )
        ]
        outreach_csv = self.temp_path / "outreach.csv"
        queue = generate_college_outreach_queue(colleges, outreach_csv, base_registration_url=public_url)
        self.assertEqual(len(queue), 1)
        self.assertTrue(queue[0].registration_link.startswith(public_url))
        self.assertTrue(queue[0].qr_code_link.startswith(public_url))
        self.assertNotIn("127.0.0.1", queue[0].registration_link)


if __name__ == "__main__":
    unittest.main()
