import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "authorized_contact_enrichment.py"

class AuthorizedEnrichmentTests(unittest.TestCase):
    def run_enrichment(self, academic_rows, contact_rows):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            academic = td / "academic.csv"
            contacts = td / "contacts.csv"
            output = td / "output.csv"
            unmatched = td / "unmatched.csv"
            with academic.open("w", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=list(academic_rows[0].keys()))
                writer.writeheader(); writer.writerows(academic_rows)
            with contacts.open("w", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=list(contact_rows[0].keys()))
                writer.writeheader(); writer.writerows(contact_rows)
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--academic-csv", str(academic),
                 "--contacts-csv", str(contacts), "--out", str(output), "--unmatched-out", str(unmatched)],
                capture_output=True, text=True, timeout=30
            )
            return result.returncode, result.stdout, result.stderr, output, unmatched, td

    def test_no_authorized_contact_is_attached_from_unapproved_source(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            academic = td / "academic.csv"
            contacts = td / "contacts.csv"
            output = td / "output.csv"
            with academic.open("w", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=["full_name","qualifying_university","programme","undergraduate_college_name","mobile_number","email_id"])
                writer.writeheader()
                writer.writerow({"full_name":"Sample Person","qualifying_university":"Bangalore University (BU)","programme":"Bachelor of Science (B.Sc)","undergraduate_college_name":"","mobile_number":"","email_id":""})
            with contacts.open("w", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=["student_name","university","college_name","programme","mobile_number","email_id","contact_source","contact_source_url","permission_basis","permission_reference","allowed_use","consent_status","permission_expiry"])
                writer.writeheader()
                writer.writerow({"student_name":"Sample Person","university":"Bangalore University (BU)","college_name":"Example College","programme":"Bachelor of Science (B.Sc)","mobile_number":"9876543210","email_id":"sample@example.com","contact_source":"Unknown spreadsheet","contact_source_url":"","permission_basis":"unknown","permission_reference":"","allowed_use":"marketing outreach","consent_status":"unknown","permission_expiry":""})
            result = subprocess.run([sys.executable, str(SCRIPT), "--academic-csv", str(academic), "--contacts-csv", str(contacts), "--out", str(output)], capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            with output.open(encoding="utf-8-sig", newline="") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(rows[0]["mobile_number"], "")
            self.assertEqual(rows[0]["email_id"], "")
            self.assertEqual(rows[0]["contact_join_status"], "no_authorized_contact_match")


    def test_explicit_restriction_overrides_positive_allowed_use_keywords(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            academic = td / "academic.csv"
            contacts = td / "contacts.csv"
            output = td / "output.csv"
            with academic.open("w", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=["full_name","qualifying_university","programme","undergraduate_college_name","mobile_number","email_id"])
                writer.writeheader()
                writer.writerow({"full_name":"Sample Person","qualifying_university":"Bangalore University (BU)","programme":"Bachelor of Science (B.Sc)","undergraduate_college_name":"","mobile_number":"","email_id":""})
            with contacts.open("w", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=["student_name","university","college_name","programme","mobile_number","email_id","contact_source","contact_source_url","permission_basis","permission_reference","allowed_use","consent_status","permission_expiry"])
                writer.writeheader()
                writer.writerow({"student_name":"Sample Person","university":"Bangalore University (BU)","college_name":"Example College","programme":"Bachelor of Science (B.Sc)","mobile_number":"9876543210","email_id":"sample@example.com","contact_source":"Institution-authorised opt-in for career outreach","contact_source_url":"https://example.org/consent-export","permission_basis":"institution_authorized","permission_reference":"TEST-AUTH-002","allowed_use":"career outreach; not for marketing","consent_status":"authorized","permission_expiry":""})
            result = subprocess.run([sys.executable, str(SCRIPT), "--academic-csv", str(academic), "--contacts-csv", str(contacts), "--out", str(output)], capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            with output.open(encoding="utf-8-sig", newline="") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(rows[0]["mobile_number"], "")
            self.assertEqual(rows[0]["email_id"], "")
            self.assertEqual(rows[0]["contact_join_status"], "no_authorized_contact_match")

    def test_authorized_composite_match_does_not_claim_ownership_verified(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            academic = td / "academic.csv"
            contacts = td / "contacts.csv"
            output = td / "output.csv"
            with academic.open("w", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=["full_name","qualifying_university","programme","undergraduate_college_name","mobile_number","email_id"])
                writer.writeheader()
                writer.writerow({"full_name":"Sample Person","qualifying_university":"Bangalore University (BU)","programme":"Bachelor of Science (B.Sc)","undergraduate_college_name":"","mobile_number":"","email_id":""})
            with contacts.open("w", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=["student_name","university","college_name","programme","mobile_number","email_id","contact_source","contact_source_url","permission_basis","permission_reference","allowed_use","consent_status","permission_expiry"])
                writer.writeheader()
                writer.writerow({"student_name":"Sample Person","university":"Bangalore University (BU)","college_name":"Example College","programme":"Bachelor of Science (B.Sc)","mobile_number":"9876543210","email_id":"sample@example.com","contact_source":"Institution-authorised opt-in for career outreach","contact_source_url":"https://example.org/consent-export","permission_basis":"institution_authorized","permission_reference":"TEST-AUTH-001","allowed_use":"career outreach","consent_status":"authorized","permission_expiry":""})
            result = subprocess.run([sys.executable, str(SCRIPT), "--academic-csv", str(academic), "--contacts-csv", str(contacts), "--out", str(output)], capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            with output.open(encoding="utf-8-sig", newline="") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(rows[0]["mobile_number"], "9876543210")
            self.assertEqual(rows[0]["email_id"], "sample@example.com")
            self.assertEqual(rows[0]["contact_join_status"], "matched_authorized_composite_identity")
            self.assertIn("not verified", rows[0]["contact_verification_status"].lower())
            self.assertEqual(rows[0]["contact_source_url"], "https://example.org/consent-export")

if __name__ == "__main__":
    unittest.main(verbosity=2)
