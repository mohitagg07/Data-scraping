import json
from pathlib import Path
import tempfile
import unittest

from prospect_engine.engine import normalize_record, approved_source, run_pipeline
from prospect_engine.linkedin_lead_sync import to_raw_record, LinkedInLeadSyncClient
from prospect_engine.apify_dataset import ApifyDatasetClient


class ProspectEngineTests(unittest.TestCase):
    def setUp(self):
        self.source = {
            "source_id": "approved_test_source",
            "enabled": True,
            "is_authorized": True,
            "allowed_purposes": ["mba_marketing"],
            "share_with_client": True,
            "permission_reference": "CONTRACT-001",
            "evidence_reference": "vault://evidence-001",
            "reviewed_by": "reviewer",
            "reviewed_at": "2026-12-07",
        }

    def test_source_registry_fails_closed(self):
        source = dict(self.source, is_authorized=False)
        ok, reasons = approved_source(source)
        self.assertFalse(ok)
        self.assertIn("source_not_explicitly_authorized", reasons)

    def test_student_requires_explicit_education_fields(self):
        raw = {
            "name": "A. Student", "email": "a@example.org", "mobile": "+91 98765 43210",
            "job_title": "Intern", "email_consent": "yes", "phone_consent": "yes",
            "marketing_consent": "yes",
        }
        row = normalize_record(raw, self.source, now="2026-12-07T00:00:00+00:00")
        self.assertEqual(row["record_type"], "professional")
        self.assertEqual(row["email"], "a@example.org")
        self.assertEqual(row["mobile_number"], "9876543210")
        self.assertFalse(row["email_owner_verified"])

    def test_invalid_contact_formats_are_not_exported(self):
        raw = {
            "full_name": "Bad Data", "email": "not-an-email", "mobile_number": "12345",
            "marketing_consent": True, "email_consent": True, "phone_consent": True,
        }
        row = normalize_record(raw, self.source)
        self.assertEqual(row["email"], "")
        self.assertEqual(row["mobile_number"], "")
        self.assertIn("invalid_email_syntax", row["quality_flags"])
        self.assertIn("invalid_indian_mobile_format", row["quality_flags"])

    def test_student_requires_degree_college_university_and_year(self):
        raw = {
            "full_name": "B. Student", "email": "b@example.org", "email_consent": True,
            "marketing_consent": True, "degree": "B.Com", "college_name": "City College",
            "university": "Example University", "graduation_year": "2026",
        }
        self.assertEqual(normalize_record(raw, self.source)["record_type"], "student")

    def test_unconsented_channel_is_removed(self):
        raw = {
            "full_name": "C", "email": "c@example.org", "mobile_number": "9876543210",
            "marketing_consent": True, "email_consent": True, "phone_consent": False,
        }
        row = normalize_record(raw, self.source)
        self.assertEqual(row["email"], "c@example.org")
        self.assertEqual(row["mobile_number"], "")

    def test_pipeline_deduplicates_and_refresh_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "inputs").mkdir()
            (root / "inputs" / "leads.csv").write_text(
                "full_name,email,mobile_number,degree,college_name,university,graduation_year,marketing_consent,email_consent,phone_consent\n"
                "D One,d@example.org,9876543211,BBA,ABC College,Example University,2026,yes,yes,yes\n"
                "D Duplicate,d@example.org,9876543212,BBA,ABC College,Example University,2026,yes,yes,yes\n",
                encoding="utf-8",
            )
            registry = {"sources": [dict(self.source, type="csv", path="inputs/leads.csv")]}
            reg_path = root / "registry.json"
            reg_path.write_text(json.dumps(registry), encoding="utf-8")
            report = run_pipeline(reg_path, root, root / "output")
            self.assertEqual(report["new_unique_records"], 1)
            self.assertEqual(report["student_candidates_this_run"], 1)
            self.assertEqual(report["duplicates_this_run"], 1)
            refresh = run_pipeline(reg_path, root, root / "output")
            self.assertEqual(refresh["new_unique_records"], 0)
            self.assertEqual(refresh["master_records_total"], 1)
            self.assertEqual(refresh["student_candidates_total"], 1)

    def test_apify_dataset_paginates_with_bearer_auth(self):
        class FakeResponse:
            def __init__(self, payload):
                self.payload = payload
                self.status_code = 200
            def raise_for_status(self):
                return None
            def json(self):
                return self.payload

        class FakeSession:
            def __init__(self):
                self.calls = []
            def get(self, url, headers, params, timeout):
                self.calls.append((url, headers, params, timeout))
                return FakeResponse([{"name": "A"}, {"name": "B"}] if len(self.calls) == 1 else [{"name": "C"}])

        fake = FakeSession()
        rows = list(ApifyDatasetClient("secret", session=fake).iter_items("dataset123", page_size=2))
        self.assertEqual([r["name"] for r in rows], ["A", "B", "C"])
        self.assertEqual(fake.calls[0][1]["Authorization"], "Bearer secret")
        self.assertEqual(fake.calls[1][2]["offset"], 2)

    def test_linkedin_response_mapping_uses_consent_flags(self):
        source = {
            "field_question_ids": {
                "full_name": "1", "email": "2", "mobile_number": "3", "degree": "4",
                "college_name": "5", "university": "6", "graduation_year": "7",
            },
            "consent_ids": {"mba_marketing": "10", "email": "11", "phone": "12"},
        }
        response = {
            "id": "lead-1", "submittedAt": 1765065600000, "testLead": False,
            "formResponse": {
                "answers": [
                    {"questionId": 1, "answerDetails": {"textQuestionAnswer": {"answer": "E. Student"}}},
                    {"questionId": 2, "answerDetails": {"textQuestionAnswer": {"answer": "e@example.org"}}},
                    {"questionId": 3, "answerDetails": {"textQuestionAnswer": {"answer": "9876543213"}}},
                    {"questionId": 4, "answerDetails": {"textQuestionAnswer": {"answer": "BCA"}}},
                    {"questionId": 5, "answerDetails": {"textQuestionAnswer": {"answer": "ABC College"}}},
                    {"questionId": 6, "answerDetails": {"textQuestionAnswer": {"answer": "Example University"}}},
                    {"questionId": 7, "answerDetails": {"textQuestionAnswer": {"answer": "2026"}}},
                ],
                "consentResponses": [
                    {"consentId": 10, "accepted": True},
                    {"consentId": 11, "accepted": True},
                    {"consentId": 12, "accepted": False},
                ],
            },
        }
        row = to_raw_record(response, source)
        self.assertTrue(row["mba_marketing_consent"])
        self.assertTrue(row["email_consent"])
        self.assertFalse(row["phone_consent"])
        self.assertEqual(row["degree"], "BCA")

    def test_linkedin_client_excludes_test_leads_and_paginates(self):
        class FakeResponse:
            def __init__(self, payload):
                self.payload = payload
                self.status_code = 200
            def raise_for_status(self):
                return None
            def json(self):
                return self.payload

        class FakeSession:
            def __init__(self):
                self.calls = []
            def get(self, url, headers, params, timeout):
                self.calls.append((url, headers, params, timeout))
                if len(self.calls) == 1:
                    return FakeResponse({
                        "elements": [{"id": "real", "testLead": False}, {"id": "test", "testLead": True}],
                        "paging": {"start": 0, "count": 2, "total": 3},
                    })
                return FakeResponse({
                    "elements": [{"id": "real-2", "testLead": False}],
                    "paging": {"start": 2, "count": 1, "total": 3},
                })

        fake = FakeSession()
        client = LinkedInLeadSyncClient("token", "202610", session=fake)
        rows = list(client.iter_responses("urn:li:sponsoredAccount:123", "SPONSORED", page_size=2))
        self.assertEqual([r["id"] for r in rows], ["real", "real-2"])
        self.assertEqual(len(fake.calls), 2)
        self.assertEqual(fake.calls[0][1]["X-Restli-Protocol-Version"], "2.0.0")


if __name__ == "__main__":
    unittest.main()
