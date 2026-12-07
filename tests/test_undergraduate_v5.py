import csv
import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import bcu_bu_ug_v5_pipeline as v5


class UndergradV5PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        arch_v5 = ROOT / "archive" / "historical_outputs" / "undergraduate_v5"
        cls.out = arch_v5 if (arch_v5 / "public_undergraduate_records.csv").exists() else (ROOT / "output" / "undergraduate_v5")
        if not (cls.out / "public_undergraduate_records.csv").exists():
            rc = v5.run_pipeline(ROOT / "output" / "pdfs", cls.out)
            if rc != 0:
                raise RuntimeError("V5 pipeline failed to create test outputs")
        cls.public = pd.read_csv(cls.out / "public_undergraduate_records.csv", dtype=str, keep_default_na=False)
        cls.sample = pd.read_csv(cls.out / "student_sample_50_UG.csv", dtype=str, keep_default_na=False)
        cls.wk = pd.read_csv(cls.out / "non_target_karnataka_university_records.csv", dtype=str, keep_default_na=False)
        cls.qa = pd.read_csv(cls.out / "row_level_qa_report.csv", dtype=str, keep_default_na=False)
        cls.collisions = pd.read_csv(cls.out / "identity_collision_audit.csv", dtype=str, keep_default_na=False)

    def test_numeric_cleaner_preserves_real_repeated_digits(self):
        self.assertEqual(v5.safe_doubled_text("11"), "11")
        self.assertEqual(v5.safe_doubled_text("22"), "22")
        self.assertEqual(v5.safe_doubled_text("2026"), "2026")
        self.assertEqual(v5.normalize_year_cell("22002266"), 2026)

    def test_corrected_target_counts(self):
        self.assertEqual(len(self.public), 182)
        self.assertEqual(int((self.public["qualifying_university"] == "Bengaluru City University (BCU)").sum()), 79)
        self.assertEqual(int((self.public["qualifying_university"] == "Bangalore University (BU)").sum()), 103)
        self.assertEqual(len(self.wk), 97)
        self.assertNotIn("Other Universities Within Karnataka (WK / Karnataka State Universities)", set(self.public["qualifying_university"]))

    def test_math_ranks_not_corrupted(self):
        math = self.public[self.public["academic_source_url"].str.contains("1788180811", na=False)]
        self.assertEqual(len(math), 51)
        self.assertEqual(set(math["source_rank"]), {str(i) for i in range(1, 52)})
        row = math[math["full_name"] == "Supreeth K"]
        self.assertEqual(len(row), 1)
        self.assertEqual(row.iloc[0]["source_rank"], "11")
        row2 = math[math["full_name"] == "Yashu B"]
        self.assertEqual(len(row2), 1)
        self.assertEqual(row2.iloc[0]["source_rank"], "22")

    def test_no_rank_collision_within_source_section(self):
        self.assertFalse(self.public.duplicated(["academic_source_url", "source_list_section", "source_rank"]).any())

    def test_balanced_sample_and_no_duplicate_name_strings(self):
        self.assertEqual(len(self.sample), 50)
        self.assertEqual(int((self.sample["qualifying_university"] == "Bengaluru City University (BCU)").sum()), 25)
        self.assertEqual(int((self.sample["qualifying_university"] == "Bangalore University (BU)").sum()), 25)
        normal_names = self.sample["full_name"].map(v5.norm)
        self.assertEqual(normal_names.nunique(), 50)
        keys = set(self.public["record_id"])
        self.assertTrue(set(self.sample["record_id"]).issubset(keys))

    def test_no_contact_fields_synthesized(self):
        self.assertTrue(self.public["mobile_number"].eq("").all())
        self.assertTrue(self.public["email_id"].eq("").all())
        self.assertTrue(self.sample["mobile_number"].eq("").all())
        self.assertTrue(self.sample["email_id"].eq("").all())

    def test_bcu_urls_corrected(self):
        bcu = self.public[self.public["qualifying_university"] == "Bengaluru City University (BCU)"]
        self.assertEqual(len(bcu), 79)
        self.assertTrue(bcu["academic_source_url"].eq(v5.BCU_PDF).all())
        self.assertTrue(bcu["source_listing_url"].eq(v5.BCU_LISTING).all())

    def test_repeated_names_are_flagged_not_merged(self):
        self.assertEqual(self.collisions["normalized_name"].nunique(), 5)
        flagged_names = set(self.public.loc[
            self.public["identity_collision_status"] == "POTENTIAL_NAME_COLLISION_REVIEW", "full_name"
        ].map(v5.norm))
        self.assertTrue(set(self.collisions["normalized_name"].unique()).issubset(flagged_names))
        self.assertEqual(len(self.public), 182)  # nothing was deleted based on name alone

    def test_qa_is_not_overstated_as_fully_verified(self):
        self.assertNotIn("PASSED_VERIFIED", set(self.qa["overall_qa_verdict"]))
        self.assertEqual(len(self.qa), len(self.public))
        self.assertTrue(self.qa["overall_qa_verdict"].str.contains("STRUCTURAL_CHECKS_PASS_SOURCE_REVIEW_STILL_REQUIRED").all())

    def test_record_status_does_not_overclaim_manual_verification(self):
        self.assertNotIn("PASSED_VERIFIED_UNDERGRADUATE", set(self.public["extraction_quality_status"]))
        self.assertTrue(self.public["extraction_quality_status"].eq("SOURCE_BACKED_STRUCTURAL_CHECKS_PASS_MANUAL_REVIEW_REQUIRED").all())

    def test_source_inventory_verification_claims_are_bounded(self):
        inventory = pd.read_csv(self.out / "source_inventory.csv", dtype=str, keep_default_na=False)
        self.assertEqual(len(inventory), 789)
        self.assertEqual(int(inventory["v5_verification_assessment"].str.startswith("HTTP_200_RECORDED").sum()), 44)
        self.assertEqual(int(inventory["v5_verification_assessment"].str.startswith("NO_HTTP_STATUS").sum()), 745)

    def test_college_directory_has_completeness_status(self):
        colleges = pd.read_csv(self.out / "college_master.csv", dtype=str, keep_default_na=False)
        self.assertEqual(len(colleges), 484)
        self.assertIn("directory_quality_status", colleges.columns)
        bcu = colleges[colleges["university"] == "Bengaluru City University (BCU)"]
        self.assertTrue(bcu["directory_quality_status"].eq("NAME_ONLY_DIRECTORY_ENTRY_REQUIRES_ENRICHMENT").all())

    def test_quality_report_counts_match_qa_rows(self):
        quality = pd.read_csv(self.out / "quality_report.csv", dtype=str, keep_default_na=False).set_index("metric")["count"].to_dict()
        self.assertEqual(int(quality["accepted_target_university_records"]), len(self.public))
        self.assertEqual(int(quality["qa_structural_checks_pass"]), int(self.qa["overall_qa_verdict"].str.startswith("STRUCTURAL_CHECKS_PASS").sum()))
        self.assertEqual(int(quality["qa_review_required"]), int((self.qa["overall_qa_verdict"] == "REVIEW_REQUIRED").sum()))

    def test_output_report_mentions_target_scope(self):
        report = (self.out / "RUN_REPORT_UG_V5.md").read_text(encoding="utf-8")
        self.assertIn("census of all currently enrolled undergraduate students", report)
        self.assertIn("do not identify current pre-final/final-year students", report)
        self.assertIn("97", report)
        self.assertIn("Contact enrichment was not run", report)

    def test_affiliation_pending_review_file_exists_and_segregates_wk(self):
        affil_path = self.out / "affiliation_pending_review.csv"
        self.assertTrue(affil_path.exists())
        affil_df = pd.read_csv(affil_path, dtype=str, keep_default_na=False)
        self.assertEqual(len(affil_df), 97)
        self.assertNotIn("Bengaluru City University (BCU)", set(affil_df["qualifying_university"]))
        self.assertNotIn("Bangalore University (BU)", set(affil_df["qualifying_university"]))
        self.assertTrue(affil_df["affiliation_review_status"].eq("NON_TARGET_WK_SECTION").all())

    def test_run_report_final_file_exists_and_contains_sections(self):
        final_report_path = self.out / "RUN_REPORT_FINAL.md"
        self.assertTrue(final_report_path.exists())
        text = final_report_path.read_text(encoding="utf-8")
        self.assertIn("182", text)
        self.assertIn("79", text)
        self.assertIn("103", text)
        self.assertIn("97", text)
        self.assertIn("50", text)
        self.assertIn("bcu_bu_ug_v5_pipeline.py", text)
        self.assertIn("Zero-Contact Policy", text)

if __name__ == "__main__":
    unittest.main(verbosity=2)
