"""Comprehensive Unit and Integration Tests for V10.7 Multi-Source Bulk Pipeline.

Verifies:
1. CSV import with automatic column mapping.
2. Excel (.xlsx) import with multiple column layouts.
3. Database (SQLite) import from leads table.
4. Field mapping across diverse naming conventions.
5. Duplicate removal across sources (email & mobile collisions).
6. Missing-field handling (records missing name, email, mobile, college, passing year stored in incomplete_records.csv).
7. Source-permission filtering (unauthorized sources quarantined in quarantined_records.csv).
8. Incremental execution (previously delivered leads preserved, no duplicates on rerun).
9. Final 5-column CSV export format (strictly: name,email,mobile_number,college_name,passing_year).
"""
from __future__ import annotations

import csv
import io
import json
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest

import pandas as pd

from v10_7_engine.bulk_lead_acquisition import (
    MultiSourceLeadPipeline,
    CLIENT_COLUMNS,
    TARGET_MARKETING_PURPOSE,
)


class TestV10_7MultiSourcePipeline(unittest.TestCase):
    """Test suite verifying all multi-source bulk acquisition operations."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.mkdtemp()
        self.inputs_dir = Path(self.temp_dir) / "inputs"
        self.output_dir = Path(self.temp_dir) / "output"
        self.db_path = Path(self.temp_dir) / "data" / "leads.db"
        self.inputs_dir.mkdir(parents=True, exist_ok=True)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        # Initialize SQLite DB
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE leads (
                lead_id TEXT PRIMARY KEY,
                full_name TEXT,
                university TEXT,
                college_name TEXT,
                course TEXT,
                graduation_year TEXT,
                email TEXT,
                email_verification_status TEXT,
                mobile_number TEXT,
                phone_verification_status TEXT,
                email_consent TEXT,
                phone_or_messaging_consent TEXT,
                consent_timestamp TEXT,
                consent_text_version TEXT,
                purpose TEXT,
                campaign_id TEXT,
                opt_out_status TEXT DEFAULT 'active',
                created_at TEXT
            )
        """)
        conn.commit()
        conn.close()

        self.pipeline = MultiSourceLeadPipeline(
            inputs_dir=self.inputs_dir,
            output_dir=self.output_dir,
            db_path=self.db_path
        )

    def tearDown(self) -> None:
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def authorize_source(
        self,
        filename: str,
        permission_reference: str,
        authorized_sheets: list[str] | None = None,
    ) -> None:
        """Write an explicit manifest entry for a consented, verified source."""
        manifest_path = self.inputs_dir / "source_manifest.json"
        manifest = {}
        if manifest_path.exists():
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest[filename] = {
            "source_type": "institution_tpo_partnership",
            "is_authorized": True,
            "permission_reference": permission_reference,
            "allowed_purpose": TARGET_MARKETING_PURPOSE,
            "student_consent_confirmed": True,
            "contacts_verified": True,
        }
        if authorized_sheets is not None:
            manifest[filename]["authorized_sheets"] = authorized_sheets
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    def test_01_csv_import_and_field_mapping(self) -> None:
        """Requirement 1 & 4: CSV files imported and mapped to 5 required fields."""
        csv_file = self.inputs_dir / "tpo_partner_batch_1.csv"
        df = pd.DataFrame([
            {
                "Candidate Name": "Rajesh Sharma",
                "Email Address": "rajesh.sharma@gmail.com",
                "Contact Number": "9845112233",
                "Institution": "St Josephs College",
                "Batch Year": "2026",
                "permission_basis": "MOU-SJCC-2026-01"
            }
        ])
        df.to_csv(csv_file, index=False)
        self.authorize_source(csv_file.name, "MOU-SJCC-2026-01")

        res = self.pipeline.process_all_sources()
        self.assertEqual(res["eligible_client_leads"], 1)

        # Check client_leads.csv
        client_df = pd.read_csv(self.pipeline.client_leads_csv)
        self.assertEqual(list(client_df.columns), CLIENT_COLUMNS)
        self.assertEqual(len(client_df), 1)
        self.assertEqual(client_df.iloc[0]["name"], "Rajesh Sharma")
        self.assertEqual(client_df.iloc[0]["email"], "rajesh.sharma@gmail.com")
        self.assertEqual(str(client_df.iloc[0]["mobile_number"]), "9845112233")
        self.assertEqual(client_df.iloc[0]["college_name"], "St Josephs College")
        self.assertEqual(str(client_df.iloc[0]["passing_year"]), "2026")

    def test_02_excel_import(self) -> None:
        """Requirement 2: Excel (.xlsx) files imported cleanly."""
        xlsx_file = self.inputs_dir / "college_partner_leads.xlsx"
        df = pd.DataFrame([
            {
                "student_name": "Meera Patel",
                "student_email": "meera.patel@gmail.com",
                "phone": "+91 9845223344",
                "college_name": "Mount Carmel College",
                "graduation_year": 2026,
                "permission_reference": "TPO-MCC-2026-A"
            }
        ])
        df.to_excel(xlsx_file, index=False)
        self.authorize_source(xlsx_file.name, "TPO-MCC-2026-A", ["Sheet1"])

        res = self.pipeline.process_all_sources()
        self.assertEqual(res["eligible_client_leads"], 1)

        client_df = pd.read_csv(self.pipeline.client_leads_csv)
        self.assertEqual(client_df.iloc[0]["name"], "Meera Patel")
        self.assertEqual(str(client_df.iloc[0]["mobile_number"]), "9845223344")

    def test_03_database_import(self) -> None:
        """Requirement 3: Database (SQLite) voluntary registrations ingested."""
        conn = sqlite3.connect(self.db_path)
        with conn:
            conn.execute("""
                INSERT INTO leads (
                    lead_id, full_name, college_name, graduation_year,
                    email, email_verification_status, mobile_number, phone_verification_status,
                    email_consent, phone_or_messaging_consent, consent_timestamp,
                    consent_text_version, purpose, campaign_id, opt_out_status, created_at
                ) VALUES (
                    'LEAD-VOL-1', 'Amit Verma', 'BMS College', '2025',
                    'amit.verma@gmail.com', 'verified_token_confirmed',
                    '9845334455', 'verified_otp_confirmed', 'granted', 'granted',
                    '2026-11-01T10:00:00Z', 'DPDP_CONSENT_V2_2026_10',
                    'Educational course counseling, skill development masterclasses, and certified career updates.',
                    'ONLINE_MBA_ORGANIC', 'active', '2026-11-01T10:00:00Z'
                )
            """)
            conn.execute("""
                CREATE TABLE verifications (
                    lead_id TEXT,
                    contact_type TEXT,
                    provider_used TEXT,
                    execution_mode TEXT,
                    result_status TEXT,
                    failure_reason TEXT
                )
            """)
            conn.executemany(
                "INSERT INTO verifications VALUES (?, ?, ?, ?, ?, ?)",
                [
                    ("LEAD-VOL-1", "email", "Amazon SES", "configured_provider", "verification_email_dispatched", ""),
                    ("LEAD-VOL-1", "mobile", "Twilio", "configured_provider", "otp_dispatched", ""),
                ],
            )
        conn.close()

        res = self.pipeline.process_all_sources()
        self.assertEqual(res["eligible_client_leads"], 1)

        client_df = pd.read_csv(self.pipeline.client_leads_csv)
        self.assertEqual(client_df.iloc[0]["name"], "Amit Verma")

    def test_04_duplicate_removal_across_sources(self) -> None:
        """Requirement 5: Duplicate contacts across datasets are detected and suppressed."""
        # Source 1 (CSV)
        csv1 = self.inputs_dir / "tpo_source_1.csv"
        pd.DataFrame([
            {
                "student_name": "Kavya Murthy",
                "email": "kavya.m@gmail.com",
                "mobile_number": "9845445566",
                "college_name": "National College",
                "passing_year": "2026",
                "permission_reference": "MOU-NC-01"
            }
        ]).to_csv(csv1, index=False)
        self.authorize_source(csv1.name, "MOU-NC-01")

        # Source 2 (CSV with duplicate phone and duplicate email)
        csv2 = self.inputs_dir / "tpo_source_2.csv"
        pd.DataFrame([
            {
                "student_name": "Kavya Murthy (Duplicate)",
                "email": "kavya.m@gmail.com", # Duplicate email
                "mobile_number": "9845445566", # Duplicate mobile
                "college_name": "National College",
                "passing_year": "2026",
                "permission_reference": "MOU-NC-02"
            }
        ]).to_csv(csv2, index=False)
        self.authorize_source(csv2.name, "MOU-NC-02")

        res = self.pipeline.process_all_sources()
        self.assertEqual(res["eligible_client_leads"], 1)
        self.assertEqual(res["duplicate_records"], 1)

        dup_df = pd.read_csv(self.pipeline.duplicate_records_csv)
        self.assertEqual(len(dup_df), 1)
        self.assertIn("DUPLICATE_EMAIL", dup_df.iloc[0]["duplicate_match_key"])

    def test_05_missing_field_handling(self) -> None:
        """Requirement 6: Incomplete records missing any of 5 fields are stored separately."""
        csv_file = self.inputs_dir / "incomplete_input.csv"
        pd.DataFrame([
            {
                "student_name": "Suresh Kumar",
                "email": "suresh.k@gmail.com",
                "mobile_number": "", # Missing mobile
                "college_name": "GFGC Vijayanagar",
                "passing_year": "2026",
                "permission_reference": "REF-01"
            },
            {
                "student_name": "Deepa Rao",
                "email": "deepa.rao@gmail.com",
                "mobile_number": "9845556677",
                "college_name": "GFGC Vijayanagar",
                "passing_year": "", # Missing passing year
                "permission_reference": "REF-02"
            }
        ]).to_csv(csv_file, index=False)

        res = self.pipeline.process_all_sources()
        self.assertEqual(res["eligible_client_leads"], 0)
        self.assertEqual(res["incomplete_records"], 2)

        inc_df = pd.read_csv(self.pipeline.incomplete_records_csv)
        self.assertEqual(len(inc_df), 2)
        self.assertIn("mobile_number", inc_df.iloc[0]["missing_fields"])
        self.assertIn("passing_year", inc_df.iloc[1]["missing_fields"])

    def test_06_source_permission_quarantine(self) -> None:
        """Requirement 7: Unauthorized datasets without documented permission are quarantined."""
        # Unverified file without permission reference
        csv_file = self.inputs_dir / "unverified_broker_sample.csv"
        pd.DataFrame([
            {
                "student_name": "Anil Deshmukh",
                "email": "anil.d@gmail.com",
                "mobile_number": "9845667788",
                "college_name": "RV College",
                "passing_year": "2026"
                # No permission reference!
            }
        ]).to_csv(csv_file, index=False)

        res = self.pipeline.process_all_sources()
        self.assertEqual(res["eligible_client_leads"], 0)
        self.assertEqual(res["quarantined_records"], 1)

        q_df = pd.read_csv(self.pipeline.quarantined_records_csv)
        self.assertEqual(len(q_df), 1)
        self.assertEqual(q_df.iloc[0]["name"], "Anil Deshmukh")

    def test_07_incremental_execution_preserves_records(self) -> None:
        """Requirement 8: Incremental runs preserve previously delivered records and prevent duplicates."""
        csv1 = self.inputs_dir / "tpo_batch_1.csv"
        pd.DataFrame([
            {
                "student_name": "Pooja Hegde",
                "email": "pooja.h@gmail.com",
                "mobile_number": "9845778899",
                "college_name": "Christ College",
                "passing_year": "2026",
                "permission_reference": "MOU-CHRIST-01"
            }
        ]).to_csv(csv1, index=False)
        self.authorize_source(csv1.name, "MOU-CHRIST-01")

        # Run 1
        res1 = self.pipeline.process_all_sources()
        self.assertEqual(res1["eligible_client_leads"], 1)
        self.assertEqual(res1["newly_added_leads"], 1)

        # Run 2 without changes: Should be 1 lead, 0 newly added leads
        res2 = self.pipeline.process_all_sources()
        self.assertEqual(res2["eligible_client_leads"], 1)
        self.assertEqual(res2["newly_added_leads"], 0)

        # Add new batch in Run 3
        csv2 = self.inputs_dir / "tpo_batch_2.csv"
        pd.DataFrame([
            {
                "student_name": "Vijay Shankar",
                "email": "vijay.s@gmail.com",
                "mobile_number": "9845889900",
                "college_name": "Christ College",
                "passing_year": "2026",
                "permission_reference": "MOU-CHRIST-02"
            }
        ]).to_csv(csv2, index=False)
        self.authorize_source(csv2.name, "MOU-CHRIST-02")

        res3 = self.pipeline.process_all_sources()
        self.assertEqual(res3["eligible_client_leads"], 2)
        self.assertEqual(res3["newly_added_leads"], 1)

    def test_08_final_five_column_csv_schema(self) -> None:
        """Requirement 9: Final client CSV has exactly 5 columns in exact order."""
        csv1 = self.inputs_dir / "tpo_valid.csv"
        pd.DataFrame([
            {
                "student_name": "Deepak Joshi",
                "email": "deepak.j@gmail.com",
                "mobile_number": "9845990011",
                "college_name": "Dayananda Sagar",
                "passing_year": "2025",
                "permission_reference": "MOU-DSC-01"
            }
        ]).to_csv(csv1, index=False)
        self.authorize_source(csv1.name, "MOU-DSC-01")

        self.pipeline.process_all_sources()
        with open(self.pipeline.client_leads_csv, "r", encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            header = next(reader)
            first_row = next(reader)

        self.assertEqual(header, CLIENT_COLUMNS)
        self.assertEqual(len(header), 5)
        self.assertEqual(first_row, ["Deepak Joshi", "deepak.j@gmail.com", "9845990011", "Dayananda Sagar", "2025"])


    def test_09_excel_import_reads_every_sheet_and_tracks_sheet_name(self) -> None:
        workbook_path = self.inputs_dir / "multi_sheet_contacts.xlsx"
        with pd.ExcelWriter(workbook_path) as writer:
            pd.DataFrame([{
                "student_name": "First Sheet Student",
                "email": "first.sheet@example.org",
                "mobile_number": "9845111122",
                "college_name": "College One",
                "passing_year": "2026",
            }]).to_excel(writer, sheet_name="First", index=False)
            pd.DataFrame([{
                "student_name": "Second Sheet Student",
                "email": "second.sheet@example.org",
                "mobile_number": "9845222233",
                "college_name": "College Two",
                "passing_year": "2027",
            }]).to_excel(writer, sheet_name="Second", index=False)

        source = self.pipeline.discover_input_sources()[0]
        rows = self.pipeline.read_records_from_source(source)
        self.assertEqual(len(rows), 2)
        self.assertEqual({row["source_sheet_name"] for row in rows}, {"First", "Second"})
        self.assertTrue(all(not row["source_is_authorized"] for row in rows))

    def test_10_filename_and_row_reference_do_not_authorize_a_source(self) -> None:
        csv_file = self.inputs_dir / "tpo_authorized_contacts.csv"
        pd.DataFrame([{
            "student_name": "Unapproved Import",
            "email": "unapproved.import@example.org",
            "mobile_number": "9845333344",
            "college_name": "College X",
            "passing_year": "2027",
            "permission_reference": "FREE_TEXT_NOT_EVIDENCE",
        }]).to_csv(csv_file, index=False)

        sources = self.pipeline.discover_input_sources()
        self.assertEqual(len(sources), 1)
        self.assertFalse(sources[0]["is_authorized"])
        result = self.pipeline.process_all_sources()
        self.assertEqual(result["eligible_client_leads"], 0)
        self.assertEqual(result["quarantined_records"], 1)

    def test_11_unauthorized_duplicate_cannot_block_authorized_record(self) -> None:
        unapproved = self.inputs_dir / "aaa_external_import.csv"
        approved = self.inputs_dir / "tpo_approved_batch.csv"
        shared = {
            "student_name": "Same Contact",
            "email": "same.contact@example.org",
            "mobile_number": "9845444455",
            "college_name": "College Y",
            "passing_year": "2027",
        }
        pd.DataFrame([shared]).to_csv(unapproved, index=False)
        pd.DataFrame([shared]).to_csv(approved, index=False)
        self.authorize_source(approved.name, "MOU-COLLEGE-Y-01")

        result = self.pipeline.process_all_sources()
        self.assertEqual(result["eligible_client_leads"], 1)
        self.assertEqual(result["quarantined_records"], 1)
        self.assertEqual(result["duplicate_records"], 0)


    def test_12_opt_out_registry_removes_old_and_blocks_new_deliveries(self) -> None:
        csv_file = self.inputs_dir / "tpo_approved_contacts.csv"
        row = {
            "student_name": "Suppressed Contact",
            "email": "suppressed.contact@example.org",
            "mobile_number": "9845666677",
            "college_name": "College Z",
            "passing_year": "2027",
        }
        pd.DataFrame([row]).to_csv(csv_file, index=False)
        self.authorize_source(csv_file.name, "MOU-COLLEGE-Z-01")

        # Simulate a previously exported row and a later opt-out.
        pd.DataFrame([{
            "name": row["student_name"],
            "email": row["email"],
            "mobile_number": row["mobile_number"],
            "college_name": row["college_name"],
            "passing_year": row["passing_year"],
        }], columns=CLIENT_COLUMNS).to_csv(self.pipeline.client_leads_csv, index=False)

        conn = sqlite3.connect(self.db_path)
        conn.execute(
            "CREATE TABLE opt_outs (identifier_normalized TEXT PRIMARY KEY)"
        )
        conn.execute(
            "INSERT INTO opt_outs(identifier_normalized) VALUES (?)",
            (row["email"],),
        )
        conn.commit()
        conn.close()

        result = self.pipeline.process_all_sources()
        self.assertEqual(result["eligible_client_leads"], 0)
        self.assertEqual(result["rejected_records"], 1)
        final_rows = pd.read_csv(self.pipeline.client_leads_csv)
        self.assertEqual(len(final_rows), 0)

if __name__ == "__main__":
    unittest.main()
