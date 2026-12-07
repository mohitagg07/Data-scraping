"""
Unit tests for Undergraduate v6 reconciled pipeline.
"""
import json
import os
import unittest
from pathlib import Path

import pandas as pd

import bcu_bu_ug_v6_pipeline as v6

ROOT = Path(__file__).resolve().parents[1]


class UndergraduateV6Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = ROOT / "output" / "undergraduate_v6"
        if not (cls.out / "public_undergraduate_records.csv").exists():
            rc = v6.run_v6_pipeline(ROOT / "output" / "pdfs", cls.out)
            if rc != 0:
                raise RuntimeError("V6 pipeline execution failed")
        cls.public = pd.read_csv(cls.out / "public_undergraduate_records.csv", dtype=str, keep_default_na=False)
        cls.sample = pd.read_csv(cls.out / "student_sample_50_UG.csv", dtype=str, keep_default_na=False)
        cls.affil = pd.read_csv(cls.out / "affiliation_pending_review.csv", dtype=str, keep_default_na=False)
        cls.wk = pd.read_csv(cls.out / "non_target_karnataka_university_records.csv", dtype=str, keep_default_na=False)
        cls.collisions = pd.read_csv(cls.out / "identity_collision_audit.csv", dtype=str, keep_default_na=False)
        cls.rejected = pd.read_csv(cls.out / "rejected_records.csv", dtype=str, keep_default_na=False)
        cls.unresolved = pd.read_csv(cls.out / "unresolved_records.csv", dtype=str, keep_default_na=False)
        cls.qa = pd.read_csv(cls.out / "row_level_qa_report.csv", dtype=str, keep_default_na=False)
        cls.quality = pd.read_csv(cls.out / "quality_report.csv", dtype=str, keep_default_na=False).set_index("metric")["count"].to_dict()

    def test_v6_outputs_exist(self):
        req = [
            "public_undergraduate_records.csv",
            "student_sample_50_UG.csv",
            "affiliation_pending_review.csv",
            "non_target_karnataka_university_records.csv",
            "identity_collision_audit.csv",
            "rank_reconciliation.csv",
            "rejected_records.csv",
            "unresolved_records.csv",
            "college_master.csv",
            "source_inventory.csv",
            "row_level_qa_report.csv",
            "quality_report.csv",
            "RUN_REPORT_V6.md",
            "RUN_MANIFEST.json",
        ]
        for name in req:
            self.assertTrue((self.out / name).exists(), f"Missing required V6 file: {name}")

    def test_v6_target_and_wk_counts(self):
        self.assertEqual(len(self.public), 182)
        bcu_count = int((self.public["qualifying_university"] == "Bengaluru City University (BCU)").sum())
        bu_count = int((self.public["qualifying_university"] == "Bangalore University (BU)").sum())
        self.assertEqual(bcu_count, 79)
        self.assertEqual(bu_count, 103)
        self.assertEqual(len(self.affil), 97)
        self.assertEqual(len(self.wk), 97)
        self.assertNotIn("Bengaluru City University (BCU)", set(self.affil["qualifying_university"]))
        self.assertNotIn("Bangalore University (BU)", set(self.affil["qualifying_university"]))

    def test_v6_sample_recent_graduates_and_balance(self):
        self.assertEqual(len(self.sample), 50)
        self.assertEqual(int((self.sample["qualifying_university"] == "Bengaluru City University (BCU)").sum()), 25)
        self.assertEqual(int((self.sample["qualifying_university"] == "Bangalore University (BU)").sum()), 25)
        # All sample records must be recent graduates (2024-2026)
        recent_years = {"2024", "2025", "2026"}
        self.assertTrue(set(self.sample["ug_year_of_completion"]).issubset(recent_years))
        # 50 distinct normalized names
        self.assertEqual(self.sample["full_name"].map(v6.norm).nunique(), 50)
        # 1-to-1 linkage with master
        master_keys = set(self.public["record_id"])
        self.assertTrue(set(self.sample["record_id"]).issubset(master_keys))
        # Contacts blank
        self.assertTrue(self.sample["mobile_number"].eq("").all())
        self.assertTrue(self.sample["email_id"].eq("").all())
        self.assertTrue(self.sample["contact_source_url"].eq("").all())

    def test_v6_identity_collision_groups(self):
        self.assertEqual(len(self.collisions), 10)
        self.assertEqual(self.collisions["normalized_name"].nunique(), 5)
        expected_groups = {
            "akarsh sanjay kumar k a",
            "bindu c",
            "dhanush p",
            "jagruthi g k",
            "sandhya s",
        }
        self.assertEqual(set(self.collisions["normalized_name"].unique()), expected_groups)
        # Records preserved with separate record IDs
        flagged = self.public[self.public["identity_collision_status"] == "POTENTIAL_NAME_COLLISION_REVIEW"]
        self.assertEqual(len(flagged), 10)
        self.assertEqual(len(self.public), 182)

    def test_v6_rejected_records_breakdown(self):
        self.assertEqual(len(self.rejected), 150)
        math_rej = self.rejected[self.rejected["source_document"].str.contains("1788180811")]
        phys_rej = self.rejected[self.rejected["source_document"].str.contains("1788158001")]
        self.assertEqual(len(math_rej), 84)
        self.assertEqual(len(phys_rej), 66)

    def test_v6_unresolved_records_breakdown(self):
        self.assertEqual(len(self.unresolved), 24)
        chem_unr = self.unresolved[self.unresolved["source_document"].str.contains("1787824253")]
        phys_unr = self.unresolved[self.unresolved["source_document"].str.contains("1788158001")]
        self.assertEqual(len(chem_unr), 22)
        self.assertEqual(len(phys_unr), 2)

    def test_v6_qa_report_verdicts_and_status_separation(self):
        self.assertEqual(len(self.qa), 182)
        self.assertTrue(self.qa["structural_validation_status"].eq("PASS").all())
        self.assertTrue(self.qa["source_cell_verification_status"].eq("MANUAL_REVIEW_REQUIRED").all())
        self.assertTrue(self.qa["overall_qa_verdict"].str.startswith("STRUCTURAL_CHECKS_PASS_SOURCE_REVIEW_STILL_REQUIRED").all())

    def test_v6_quality_report_metrics_reconciliation(self):
        self.assertEqual(int(self.quality["total_candidate_rows_processed"]), 453)
        self.assertEqual(int(self.quality["raw_candidate_records_extracted"]), 279)
        self.assertEqual(int(self.quality["accepted_target_university_records"]), 182)
        self.assertEqual(int(self.quality["accepted_bcu_records"]), 79)
        self.assertEqual(int(self.quality["accepted_bu_records"]), 103)
        self.assertEqual(int(self.quality["non_target_wk_records_separate"]), 97)
        self.assertEqual(int(self.quality["rejected_records"]), 150)
        self.assertEqual(int(self.quality["unresolved_records"]), 24)
        self.assertEqual(int(self.quality["qa_structural_checks_pass"]), 182)
        self.assertEqual(int(self.quality["qa_structural_checks_fail"]), 0)
        self.assertEqual(int(self.quality["qa_manual_source_review_required"]), 182)

    def test_v6_manifest_and_report_exist(self):
        manifest_path = self.out / "RUN_MANIFEST.json"
        self.assertTrue(manifest_path.exists())
        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest = json.load(f)
        self.assertEqual(manifest["pipeline_version"], "V6.0-reconciled")
        self.assertIn("input_files", manifest)
        self.assertIn("output_files", manifest)
        self.assertEqual(len(manifest["input_files"]), 4)

        report_path = self.out / "RUN_REPORT_V6.md"
        self.assertTrue(report_path.exists())
        text = report_path.read_text(encoding="utf-8")
        self.assertIn("453", text)
        self.assertIn("182", text)
        self.assertIn("Akarsh Sanjay Kumar K A", text)
        self.assertIn("84", text)
        self.assertIn("66", text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
