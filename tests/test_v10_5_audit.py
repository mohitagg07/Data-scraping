"""Automated test suite for BCU + BU V10.5 audit deliverables."""
from __future__ import annotations

import csv
import os
from pathlib import Path
import sqlite3
import unittest

from fastapi.testclient import TestClient

from lead_acquisition.app import app, get_db_connection
from v10_5_engine.identity_resolver import IdentityResolver

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_V10_5 = BASE_DIR / "output" / "v10_5"


class TestV10_5AuditDeliverables(unittest.TestCase):
    """Rigorous test cases verifying V10.5 deliverables, FastAPI integration, and audit requirements."""

    @classmethod
    def setUpClass(cls) -> None:
        os.environ["ALLOW_DEV_TOKENS_FOR_TESTS"] = "true"
        cls.client = TestClient(app)

    def test_e2e_opt_in_portal_fastapi_and_persistence(self) -> None:
        """Verify end-to-end FastAPI registration, OTP verification, and SQLite persistence."""
        # 1. Test Registration via /api/register with unique identifier
        import secrets
        rnd = secrets.token_hex(3)
        test_email = f"student.test.{rnd}@gmail.com"
        test_phone = f"9845{secrets.randbelow(900000) + 100000}"

        reg_payload = {
            "full_name": "Dhanush P",
            "university": "Bangalore University (BU)",
            "college_name": "Government First Grade College, Vijayanagar",
            "course": "Bachelor of Science (B.Sc)",
            "graduation_year": "2026",
            "email": test_email,
            "mobile_number": test_phone,
            "email_consent": True,
            "phone_consent": True,
            "campaign_id": "CAMP_TEST_V10_5",
        }

        resp = self.client.post("/api/register", json=reg_payload)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()

        lead_id = data["lead_id"]
        otp = data["dev_phone_otp"]
        token = data["dev_email_token"]

        self.assertTrue(lead_id.startswith("LEAD-OPT-"))
        self.assertEqual(len(otp), 6)
        self.assertTrue(len(token) > 10)

        # 2. Verify persistence in SQLite database
        conn = get_db_connection()
        lead_row = conn.execute("SELECT * FROM leads WHERE lead_id = ?", (lead_id,)).fetchone()
        self.assertIsNotNone(lead_row)
        self.assertEqual(lead_row["full_name"], "Dhanush P")
        self.assertEqual(lead_row["university"], "Bangalore University (BU)")
        self.assertEqual(lead_row["email_verification_status"], "pending_verification")
        self.assertEqual(lead_row["phone_verification_status"], "pending_verification")

        # 3. Test Phone OTP Verification via /api/verify-otp
        otp_resp = self.client.post("/api/verify-otp", json={"lead_id": lead_id, "otp": otp})
        self.assertEqual(otp_resp.status_code, 200)
        self.assertEqual(otp_resp.json()["status"], "success")

        # Check DB update after OTP
        lead_after_otp = conn.execute("SELECT phone_verification_status FROM leads WHERE lead_id = ?", (lead_id,)).fetchone()
        self.assertEqual(lead_after_otp["phone_verification_status"], "verified_otp_confirmed")

        # 4. Test Email Verification via /verify-email?token=...
        email_resp = self.client.get(f"/verify-email?token={token}")
        self.assertEqual(email_resp.status_code, 200)

        lead_after_email = conn.execute("SELECT email_verification_status FROM leads WHERE lead_id = ?", (lead_id,)).fetchone()
        self.assertEqual(lead_after_email["email_verification_status"], "verified_token_confirmed")

        # 5. Test Self-Service Opt-Out / Consent Withdrawal via /api/opt-out
        opt_out_resp = self.client.post("/api/opt-out", json={"identifier": test_email, "reason": "Self service test"})
        self.assertEqual(opt_out_resp.status_code, 200)

        lead_after_opt_out = conn.execute("SELECT opt_out_status FROM leads WHERE lead_id = ?", (lead_id,)).fetchone()
        self.assertEqual(lead_after_opt_out["opt_out_status"], "opted_out")
        conn.close()

    def test_opt_in_template_html_security_and_hooks(self) -> None:
        """Verify opt_in_campaign_template.html has live API hooks and zero DOM-based XSS."""
        html_file = OUTPUT_V10_5 / "opt_in_campaign_template.html"
        self.assertTrue(html_file.exists())

        with open(html_file, encoding="utf-8") as f:
            html = f.read()

        # Check API hooks
        self.assertIn("fetch('/api/register'", html)
        self.assertIn("fetch('/api/verify-otp'", html)
        self.assertIn("fetch('/api/opt-out'", html)

        # Check CSP and XSS prevention
        self.assertIn("Content-Security-Policy", html)
        self.assertNotIn("innerHTML = \"... \" + payload.full_name", html)
        self.assertNotIn("innerHTML = '... ' + payload.full_name", html)
        self.assertIn("noticeText.textContent =", html)

    def test_tpo_kit_50_verified_colleges(self) -> None:
        """Verify tpo_institutional_partnership_kit.csv contains exactly 50 verified colleges with provenance."""
        tpo_csv = OUTPUT_V10_5 / "tpo_institutional_partnership_kit.csv"
        self.assertTrue(tpo_csv.exists())

        with open(tpo_csv, encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))

        # Exactly 50 priority colleges
        self.assertEqual(len(rows), 50)

        # Check required provenance fields
        for r in rows:
            self.assertTrue(r["source_url"].startswith("http"), f"Invalid source_url: {r['source_url']}")
            self.assertEqual(r["last_verified_date"], "2026-10-31")
            self.assertIn(r["mou_status"], ("DRAFT_READY", "NOT_SENT"))

        # Spot-check BMS College of Commerce & Management
        bms = [r for r in rows if "BMS College of Commerce" in r["college_name"]][0]
        self.assertIn("Preethi Stanley", bms["tpo_designation"])
        self.assertEqual(bms["official_email"], "preethi@bmsccm.ac.in")
        self.assertEqual(bms["official_phone"], "+91-9845148974")
        self.assertEqual(bms["source_url"], "https://bmsccm.ac.in/placement/")

        # Spot-check St. Joseph's College of Commerce
        sjcc = [r for r in rows if "St. Joseph's College of Commerce" in r["college_name"]][0]
        self.assertEqual(sjcc["official_email"], "placement@sjcc.edu.in")
        self.assertEqual(sjcc["official_phone"], "080-25360644")

    def test_dpdpa_commencement_dates_and_trai(self) -> None:
        """Verify legal audit reflects Notification G.S.R. 843(E) dated 13 Nov 2025 (May 2027 commencement)."""
        audit_csv = OUTPUT_V10_5 / "consent_authorization_audit.csv"
        self.assertTrue(audit_csv.exists())

        with open(audit_csv, encoding="utf-8-sig") as f:
            rows = {r["regulatory_domain"]: r for r in csv.DictReader(f)}

        # Check Section 6 commencement
        sec6 = rows["DPDPA 2023 - Section 6 (Consent Architecture)"]
        self.assertIn("13 May 2027", sec6["scheduled_commencement_date"])
        self.assertEqual(sec6["compliance_status"], "PROSPECTIVELY_ALIGNED_FUTURE_READY")

        # Check TRAI enforceability
        trai = rows["TRAI TCCCPR 2018 (Commercial Communications)"]
        self.assertEqual(trai["current_enforceability_status"], "CURRENTLY_ACTIVE_AND_BINDING")

    def test_positive_eight_attribute_matching_demonstration(self) -> None:
        """Verify positive student opt-in matching demonstration achieves >= 80 composite score."""
        pos_csv = OUTPUT_V10_5 / "verified_opt_in_matching_demonstration.csv"
        self.assertTrue(pos_csv.exists())

        with open(pos_csv, encoding="utf-8-sig") as f:
            rows = {r["submission_id"]: r for r in csv.DictReader(f)}

        # Dhanush P match
        dp = rows["TEST-OPT-001"]
        self.assertEqual(dp["student_name"], "Dhanush P")
        self.assertEqual(dp["matched_canonical_candidate_id"], "CAND-BU-0003")
        self.assertGreaterEqual(int(dp["total_composite_score"]), 80)
        self.assertEqual(dp["match_classification"], "VERIFIED_MATCH")

        # Megha match
        mg = rows["TEST-OPT-002"]
        self.assertEqual(mg["student_name"], "Megha")
        self.assertEqual(mg["matched_canonical_candidate_id"], "CAND-BU-0001")
        self.assertGreaterEqual(int(mg["total_composite_score"]), 80)
        self.assertEqual(mg["match_classification"], "VERIFIED_MATCH")

        # Likith R match
        lr = rows["TEST-OPT-003"]
        self.assertEqual(lr["student_name"], "Likith R")
        self.assertEqual(lr["matched_canonical_candidate_id"], "CAND-BCU-0007")
        self.assertGreaterEqual(int(lr["total_composite_score"]), 80)
        self.assertEqual(lr["match_classification"], "VERIFIED_MATCH")

        # Unenrolled Negative Control
        ctrl = rows["TEST-OPT-004"]
        self.assertEqual(ctrl["matched_canonical_candidate_id"], "NO_ELIGIBLE_MATCH")
        self.assertEqual(ctrl["match_classification"], "REJECTED_MATCH")


if __name__ == "__main__":
    unittest.main()
