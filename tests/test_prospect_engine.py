import csv
import json
from pathlib import Path
import tempfile
import unittest

from prospect_engine.engine import (
    add_suppression, approved_source, normalize_record, run_pipeline,
)


class ProspectEngineTests(unittest.TestCase):
    def setUp(self):
        self.source = {
            "source_id": "authorised_test_source",
            "type": "csv",
            "enabled": True,
            "is_authorized": True,
            "allowed_purposes": ["mba_marketing"],
            "share_with_client": True,
            "permission_reference": "TEST-CONTRACT-1",
            "evidence_reference": "vault://source-approval-1",
            "reviewed_by": "qa",
            "reviewed_at": "2026-12-08",
            "source_url": "https://provider.example.test/export",
        }
        self.good = {
            "full_name": "A Student",
            "email": "a.student@example.org",
            "mobile_number": "9876543210",
            "degree": "BCA",
            "college_name": "City College",
            "university": "City University",
            "graduation_year": "2027",
            "marketing_consent": "true",
            "email_consent": "true",
            "phone_consent": "true",
            "email_owner_verified": "false",
            "phone_owner_verified": "false",
            "consent_captured_at": "2026-12-08T10:00:00+05:30",
            "consent_version": "MBA-MARKETING-V1",
            "consent_evidence_reference": "form-response-1",
        }

    def test_source_registry_fails_closed(self):
        blocked = dict(self.source, is_authorized=False)
        ok, reasons = approved_source(blocked)
        self.assertFalse(ok)
        self.assertIn("source_not_explicitly_authorized", reasons)

    def test_student_requires_explicit_academic_fields(self):
        row = normalize_record(self.good, self.source, now="2026-12-08T00:00:00+00:00")
        self.assertEqual(row["record_type"], "student")
        self.assertEqual(row["graduation_year"], "2027")
        self.assertEqual(row["email"], "a.student@example.org")

        incomplete = dict(self.good, university="")
        row2 = normalize_record(incomplete, self.source)
        self.assertNotEqual(row2["record_type"], "student")

    def test_camel_case_name_and_position_columns_are_mapped_as_professional(self):
        raw = {
            "fullName": "Meera Rao",
            "email": "meera.rao@example.org",
            "phone": "+91 98765 43210",
            "position": "Junior Software Engineer",
        }
        row = normalize_record(raw, self.source)
        self.assertEqual(row["full_name"], "Meera Rao")
        self.assertEqual(row["job_title"], "Junior Software Engineer")
        self.assertEqual(row["record_type"], "professional")
        # Imported field mapping is not permission to use the contacts.
        self.assertEqual(row["email"], "")
        self.assertEqual(row["mobile_number"], "")

    def test_split_first_and_last_name_columns_are_combined(self):
        raw = dict(self.good)
        raw.pop("full_name")
        raw.update({"firstName": "Ria", "lastName": "Sharma"})
        row = normalize_record(raw, self.source)
        self.assertEqual(row["full_name"], "Ria Sharma")

    def test_institution_role_labels_reject_both_personal_contact_channels(self):
        row = normalize_record(
            dict(
                self.good,
                contact_type="College Office / Placement Cell",
                email_owner_verified="true",
                phone_owner_verified="true",
            ),
            self.source,
        )
        self.assertEqual(row["email"], "")
        self.assertEqual(row["mobile_number"], "")
        self.assertIn("institutional_contact_role_rejected", row["quality_flags"])

    def test_client_ready_export_requires_two_verified_channels_and_final_year_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inputs = root / "inputs"
            output = root / "output"
            inputs.mkdir()
            good = dict(
                self.good,
                email_owner_verified="true",
                phone_owner_verified="true",
                degree_level="Bachelor's Degree",
                student_status="enrolled",
                current_year_of_study="4th year",
                final_year_student="Final Year",
                academic_evidence_reference="https://university.example.edu/academic-record",
            )
            not_verified = dict(
                self.good,
                full_name="B Student",
                email="b.student@example.org",
                mobile_number="9876543211",
                source_record_id="b-2",
                email_owner_verified="true",
                phone_owner_verified="false",
                degree_level="bachelor",
                student_status="enrolled",
                current_year_of_study="final year",
                final_year_student="true",
                academic_evidence_reference="https://university.example.edu/record-b",
            )
            not_final = dict(
                self.good,
                full_name="C Student",
                email="c.student@example.org",
                mobile_number="9876543212",
                source_record_id="c-3",
                email_owner_verified="true",
                phone_owner_verified="true",
                degree_level="Bachelor's Degree",
                student_status="enrolled",
                current_year_of_study="third year",
                final_year_student="false",
                academic_evidence_reference="https://university.example.edu/record-c",
            )
            rows = [good, not_verified, not_final]
            fields = sorted({key for row in rows for key in row})
            with (inputs / "leads.csv").open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=fields)
                writer.writeheader()
                writer.writerows(rows)
            registry = {"sources": [dict(self.source, path="inputs/leads.csv")]}
            registry_path = root / "registry.json"
            registry_path.write_text(json.dumps(registry), encoding="utf-8")

            report = run_pipeline(registry_path, root, output)
            self.assertEqual(report["client_ready_leads_total"], 1)
            self.assertEqual(report["client_ready_final_year_bachelors_students_total"], 1)

            with (output / "client_ready_leads.csv").open("r", encoding="utf-8-sig", newline="") as handle:
                delivered = list(csv.DictReader(handle))
            self.assertEqual(len(delivered), 1)
            self.assertEqual(delivered[0]["email"], "a.student@example.org")
            self.assertEqual(delivered[0]["mobile_number"], "9876543210")
            self.assertEqual(delivered[0]["lead_type"], "final_year_bachelors_student")

            # Re-running after CSV persistence must not turn the string "False" into True.
            repeated = run_pipeline(registry_path, root, output)
            self.assertEqual(repeated["client_ready_final_year_bachelors_students_total"], 1)

    def test_working_professional_requires_job_title_company_and_verified_contacts(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inputs = root / "inputs"
            output = root / "output"
            inputs.mkdir()
            professional = dict(
                self.good,
                full_name="C Professional",
                email="c.professional@example.org",
                mobile_number="9876543212",
                degree="BCA",
                college_name="Example College",
                university="Example University",
                graduation_year="2023",
                degree_level="bachelor's degree",
                student_status="graduate",
                job_title="Junior Data Analyst",
                company_name="Example Analytics Ltd",
                employment_status="employed",
                email_owner_verified="true",
                phone_owner_verified="true",
            )
            fields = list(professional.keys())
            with (inputs / "leads.csv").open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=fields)
                writer.writeheader()
                writer.writerow(professional)
            registry = {"sources": [dict(self.source, path="inputs/leads.csv")]}
            registry_path = root / "registry.json"
            registry_path.write_text(json.dumps(registry), encoding="utf-8")

            report = run_pipeline(registry_path, root, output)
            self.assertEqual(report["client_ready_working_professionals_total"], 1)
            with (output / "client_ready_professional_leads.csv").open("r", encoding="utf-8-sig", newline="") as handle:
                delivered = list(csv.DictReader(handle))
            self.assertEqual(len(delivered), 1)
            self.assertEqual(delivered[0]["lead_type"], "working_professional")
            self.assertEqual(delivered[0]["company_name"], "Example Analytics Ltd")

    def test_office_manager_is_not_mistaken_for_a_college_office_contact(self):
        row = normalize_record(
            dict(
                self.good,
                full_name="Office Manager Person",
                degree="",
                college_name="",
                university="",
                graduation_year="",
                job_title="Office Manager",
                company_name="Example Services Ltd",
                employment_status="employed",
                email_owner_verified="true",
                phone_owner_verified="true",
            ),
            self.source,
        )
        self.assertEqual(row["record_type"], "professional")
        self.assertEqual(row["email"], "a.student@example.org")
        self.assertEqual(row["mobile_number"], "9876543210")
        self.assertNotIn("institutional_contact_role_rejected", row["quality_flags"])

    def test_placement_officer_job_title_is_not_a_student_or_person_contact(self):
        row = normalize_record(
            dict(
                self.good,
                degree="",
                college_name="",
                university="",
                graduation_year="",
                job_title="Placement Officer",
                company_name="Example College",
                employment_status="employed",
                email_owner_verified="true",
                phone_owner_verified="true",
            ),
            self.source,
        )
        self.assertEqual(row["email"], "")
        self.assertEqual(row["mobile_number"], "")
        self.assertIn("institutional_contact_role_rejected", row["quality_flags"])

    def test_role_mailbox_is_never_a_student_email(self):
        row = normalize_record(dict(self.good, email="admissions@college.edu"), self.source)
        self.assertEqual(row["email"], "")
        self.assertIn("institutional_or_role_email_rejected", row["quality_flags"])

    def test_missing_consent_evidence_blanks_contacts(self):
        row = normalize_record(dict(self.good, consent_version="", consent_evidence_reference=""), self.source)
        self.assertEqual(row["email"], "")
        self.assertEqual(row["mobile_number"], "")

    def test_pipeline_detects_duplicates_and_refreshes_one_master_record(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inputs = root / "inputs"
            inputs.mkdir()
            rows = [dict(self.good), dict(self.good, source_record_id="duplicate-2", source_updated_at="later")]
            fieldnames = sorted({key for row in rows for key in row})
            with (inputs / "leads.csv").open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(rows)
            registry = {"sources": [dict(self.source, path="inputs/leads.csv")]}
            registry_path = root / "registry.json"
            registry_path.write_text(json.dumps(registry), encoding="utf-8")

            first = run_pipeline(registry_path, root, root / "output")
            self.assertEqual(first["new_unique_records_this_run"], 1)
            self.assertEqual(first["duplicates_detected_this_run"], 1)
            self.assertEqual(first["master_records_total"], 1)

            second = run_pipeline(registry_path, root, root / "output")
            self.assertEqual(second["new_unique_records_this_run"], 0)
            self.assertEqual(second["master_records_total"], 1)
            self.assertGreaterEqual(second["updated_existing_records_this_run"], 1)

    def test_email_and_phone_pointing_to_different_records_is_quarantined(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            output = root / "output"
            output.mkdir()
            master_path = output / "master_records.csv"
            columns = list(normalize_record(self.good, self.source).keys())
            record_a = normalize_record(self.good, dict(self.source, source_id="a"))
            record_b = normalize_record(
                dict(self.good, full_name="B Student", email="b@example.org", mobile_number="9876543211"),
                dict(self.source, source_id="b"),
            )
            with master_path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=columns)
                writer.writeheader()
                writer.writerows([record_a, record_b])
            incoming = dict(self.good, full_name="C Student", mobile_number="9876543211")
            input_dir = root / "inputs"
            input_dir.mkdir()
            with (input_dir / "leads.csv").open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(incoming.keys()))
                writer.writeheader()
                writer.writerow(incoming)
            registry = {"sources": [dict(self.source, path="inputs/leads.csv")]}
            path = root / "registry.json"
            path.write_text(json.dumps(registry), encoding="utf-8")
            result = run_pipeline(path, root, output)
            self.assertEqual(result["identity_conflicts_this_run"], 1)
            self.assertEqual(result["new_unique_records_this_run"], 0)

    def test_shared_existing_phone_removes_both_records_from_client_output(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            output = root / "output"
            output.mkdir()
            master_path = output / "master_records.csv"
            first = normalize_record(self.good, dict(self.source, source_id="first"))
            second = normalize_record(
                dict(self.good, full_name="Different Student", email="other@example.org"),
                dict(self.source, source_id="second"),
            )
            with master_path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(first.keys()))
                writer.writeheader()
                writer.writerows([first, second])
            path = root / "registry.json"
            path.write_text(json.dumps({"sources": []}), encoding="utf-8")
            result = run_pipeline(path, root, output)
            self.assertEqual(result["mba_marketing_candidates_total"], 0)
            self.assertEqual(result["suppression_entries_total"], 1)
            with master_path.open("r", encoding="utf-8-sig", newline="") as handle:
                master = list(csv.DictReader(handle))
            self.assertTrue(all(not row["mobile_number"] for row in master))
            self.assertTrue(all("identity_review_required" in row["quality_flags"] for row in master))

    def test_persistent_suppression_blocks_future_import(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            output = root / "output"
            add_suppression(output, "email", self.good["email"], "opt_out")
            inputs = root / "inputs"
            inputs.mkdir()
            with (inputs / "leads.csv").open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(self.good.keys()))
                writer.writeheader()
                writer.writerow(self.good)
            registry = {"sources": [dict(self.source, path="inputs/leads.csv")]}
            path = root / "registry.json"
            path.write_text(json.dumps(registry), encoding="utf-8")
            result = run_pipeline(path, root, output)
            self.assertEqual(result["quarantined_this_run"], 1)
            self.assertEqual(result["master_records_total"], 0)


if __name__ == "__main__":
    unittest.main()
