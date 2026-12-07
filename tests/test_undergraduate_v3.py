"""
Unit tests for Undergraduate v3 scraper, reconciliation, and data quality validation.
"""
import unittest
import os
import pandas as pd
from bcu_bu_ug_v3_scraper import (
    STUDENT_COLUMNS_V3,
    RANK_RECONCILIATION_COLUMNS,
    QA_COLUMNS_V3,
    REJECTED_COLUMNS_V3,
    UNRESOLVED_COLUMNS_V3,
    clean_bcu_name,
    format_student_status,
)


def _resolve_v3_path(rel_path: str) -> str:
    if os.path.exists(rel_path):
        return rel_path
    arch_path = rel_path.replace("output/undergraduate_v3", "archive/historical_outputs/undergraduate_v3")
    return arch_path if os.path.exists(arch_path) else rel_path


class UndergraduateV3Tests(unittest.TestCase):
    def test_clean_bcu_name(self):
        """Verify full name cleanup restores initials and surnames without truncation."""
        self.assertEqual(clean_bcu_name("Likith R"), "Likith R")
        self.assertEqual(clean_bcu_name("Ananya M Chandawar"), "Ananya M Chandawar")
        self.assertEqual(clean_bcu_name("Navya.L"), "Navya L")
        self.assertEqual(clean_bcu_name("Kavva S A"), "Kavya S A")
        self.assertEqual(clean_bcu_name("N iveditha.L"), "Niveditha L")
        self.assertEqual(clean_bcu_name("Priyadarsh ini S"), "Priyadarshini S")

    def test_status_format_recent_cutoff(self):
        """Verify explicit recent-graduate cutoff (2024-2026) vs earlier batches."""
        self.assertEqual(format_student_status(2026), "Recent Undergraduate Graduate (2026 Batch)")
        self.assertEqual(format_student_status(2025), "Recent Undergraduate Graduate (2025 Batch)")
        self.assertEqual(format_student_status(2024), "Recent Undergraduate Graduate (2024 Batch)")
        self.assertEqual(format_student_status(2023), "Undergraduate Graduate (Earlier Batch - 2023)")
        self.assertEqual(format_student_status(2020), "Undergraduate Graduate (Earlier Batch - 2020)")

    def test_rank_reconciliation_79_ranks(self):
        """Verify BCU M.Com ranks 1 to 79 are fully reconciled."""
        rec_path = _resolve_v3_path("output/undergraduate_v3/rank_reconciliation.csv")
        self.assertTrue(os.path.exists(rec_path), f"{rec_path} must exist")
        df_rec = pd.read_csv(rec_path)
        self.assertEqual(len(df_rec), 79, "BCU rank reconciliation must contain all 79 ranks")
        self.assertEqual(list(df_rec.columns), RANK_RECONCILIATION_COLUMNS)
        self.assertEqual(df_rec["source_rank"].min(), 1)
        self.assertEqual(df_rec["source_rank"].max(), 79)
        self.assertTrue((df_rec["source_rank"] == list(range(1, 80))).all())

        # Check full names preserved in reconciliation
        rank1 = df_rec[df_rec["source_rank"] == 1].iloc[0]
        self.assertEqual(rank1["candidate_name_clean"], "Likith R")
        rank8 = df_rec[df_rec["source_rank"] == 8].iloc[0]
        self.assertEqual(rank8["candidate_name_clean"], "Ananya M Chandawar")

    def test_sample_50_ug_schema_and_zero_synthetic_contacts(self):
        """Validate sample 50 UG dataset schema, college separation, and zero synthetic contacts."""
        sample_path = _resolve_v3_path("output/undergraduate_v3/student_sample_50_UG.csv")
        self.assertTrue(os.path.exists(sample_path), f"{sample_path} must exist")
        df50 = pd.read_csv(sample_path)
        self.assertEqual(len(df50), 50)
        self.assertEqual(list(df50.columns), STUDENT_COLUMNS_V3)

        # University balance: 25 BCU, 25 BU
        univ_counts = df50["qualifying_university"].value_counts().to_dict()
        self.assertEqual(univ_counts.get("Bengaluru City University (BCU)"), 25)
        self.assertEqual(univ_counts.get("Bangalore University (BU)"), 25)

        # Undergrad college name must be blank when not specified
        self.assertEqual(df50["undergraduate_college_name"].fillna("").str.len().max(), 0)

        # Programme level strictly Undergraduate
        for level in df50["programme_level"]:
            self.assertEqual(level, "Undergraduate")

        # Zero synthetic contacts
        self.assertEqual(df50["mobile_number"].dropna().tolist(), [])
        self.assertEqual(df50["email_id"].dropna().tolist(), [])
        for status in df50["contact_verification_status"]:
            self.assertEqual(status, "Contact unavailable")

        # Cycle must be 2026-27 and doc type must be PG Omnibus
        for cycle in df50["source_admission_cycle"]:
            self.assertEqual(cycle, "2026-27")
        for doc_type in df50["source_document_type"]:
            self.assertEqual(doc_type, "Postgraduate Admission Omnibus Merit List")

    def test_row_level_qa_report(self):
        """Verify row-level QA report verdicts."""
        qa_path = _resolve_v3_path("output/undergraduate_v3/row_level_qa_report.csv")
        self.assertTrue(os.path.exists(qa_path), f"{qa_path} must exist")
        df_qa = pd.read_csv(qa_path)
        self.assertGreater(len(df_qa), 200)
        self.assertEqual(list(df_qa.columns), QA_COLUMNS_V3)
        # All rows must pass QA
        verdicts = df_qa["overall_qa_verdict"].value_counts().to_dict()
        self.assertEqual(verdicts.get("PASSED_VERIFIED"), len(df_qa))

    def test_unresolved_records_exist(self):
        """Verify unresolved records are documented."""
        unres_path = _resolve_v3_path("output/undergraduate_v3/unresolved_records.csv")
        self.assertTrue(os.path.exists(unres_path), f"{unres_path} must exist")
        df_unres = pd.read_csv(unres_path)
        self.assertGreater(len(df_unres), 0)
        self.assertEqual(list(df_unres.columns), UNRESOLVED_COLUMNS_V3)


if __name__ == "__main__":
    unittest.main()
