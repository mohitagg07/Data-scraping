"""
Unit tests for Undergraduate v4 final correction pass.
"""
import unittest
import os
import pandas as pd
from bcu_bu_ug_v4_scraper import (
    BCU_LIVE_PDF_URL,
    BCU_LIVE_LISTING_URL,
    STUDENT_COLUMNS_V4,
    RANK_RECONCILIATION_COLUMNS_V4,
    QA_COLUMNS_V4,
    REJECTED_COLUMNS_V4,
    UNRESOLVED_COLUMNS_V4,
)


def _resolve_v4_path(rel_path: str) -> str:
    if os.path.exists(rel_path):
        return rel_path
    arch_path = rel_path.replace("output/undergraduate_v4", "archive/historical_outputs/undergraduate_v4")
    return arch_path if os.path.exists(arch_path) else rel_path


class UndergraduateV4Tests(unittest.TestCase):
    def test_bcu_live_urls(self):
        """Verify all BCU records use live official URLs and none use stale wp-content URLs."""
        pub_path = _resolve_v4_path("output/undergraduate_v4/public_undergraduate_records.csv")
        self.assertTrue(os.path.exists(pub_path))
        df = pd.read_csv(pub_path)
        bcu_rows = df[df["qualifying_university"] == "Bengaluru City University (BCU)"]
        self.assertEqual(len(bcu_rows), 79)

        for _, r in bcu_rows.iterrows():
            self.assertEqual(r["academic_source_url"], BCU_LIVE_PDF_URL)
            self.assertEqual(r["source_listing_url"], BCU_LIVE_LISTING_URL)
            self.assertNotIn("wp-content", str(r["academic_source_url"]))
            self.assertNotIn("wp-content", str(r["source_listing_url"]))

    def test_repaired_evidence(self):
        """Verify repaired academic evidence for Navya L and absence of malformed tokens."""
        pub_path = _resolve_v4_path("output/undergraduate_v4/public_undergraduate_records.csv")
        df = pd.read_csv(pub_path)

        navya = df[df["full_name"] == "Navya L"]
        self.assertEqual(len(navya), 1)
        self.assertIn("94.11%", navya.iloc[0]["academic_evidence"])
        self.assertNotIn("94 I%", navya.iloc[0]["academic_evidence"])

        # No malformed evidence in any record
        for ev in df["academic_evidence"]:
            self.assertNotIn("marks (/)", ev)
            self.assertNotIn("Rank: R1", ev)
            self.assertNotIn("Rank: R3", ev)

    def test_bu_list_sections(self):
        """Verify all records carry a documented source_list_section."""
        pub_path = _resolve_v4_path("output/undergraduate_v4/public_undergraduate_records.csv")
        df = pd.read_csv(pub_path)
        for sec in df["source_list_section"]:
            self.assertTrue(isinstance(sec, str) and len(sec) > 5)

    def test_identity_collisions(self):
        """Verify cross-department duplicate identities are flagged and preserved."""
        pub_path = _resolve_v4_path("output/undergraduate_v4/public_undergraduate_records.csv")
        df = pd.read_csv(pub_path)
        flagged = df[df["identity_collision_status"] == "POTENTIAL_CROSS_DEPARTMENT_DUPLICATE_IDENTITY"]
        flagged_names = set(flagged["full_name"].tolist())
        self.assertIn("Sandhya S", flagged_names)
        self.assertIn("Akarsh Sanjay Kumar K A", flagged_names)

    def test_reconciled_metrics(self):
        """Verify quality_report.csv counts match actual file row counts."""
        q_path = _resolve_v4_path("output/undergraduate_v4/quality_report.csv")
        self.assertTrue(os.path.exists(q_path))
        df_q = pd.read_csv(q_path).set_index("metric")["count"].to_dict()

        df_pub = pd.read_csv(_resolve_v4_path("output/undergraduate_v4/public_undergraduate_records.csv"))
        df_rej = pd.read_csv(_resolve_v4_path("output/undergraduate_v4/rejected_records.csv"))
        df_unres = pd.read_csv(_resolve_v4_path("output/undergraduate_v4/unresolved_records.csv"))

        self.assertEqual(int(df_q["total_accepted_academic_records"]), len(df_pub))
        self.assertEqual(int(df_q["total_rejected_records"]), len(df_rej))
        self.assertEqual(int(df_q["total_unresolved_records"]), len(df_unres))

    def test_qa_report_verdicts(self):
        """Verify all rows in row_level_qa_report.csv pass QA."""
        qa_path = _resolve_v4_path("output/undergraduate_v4/row_level_qa_report.csv")
        self.assertTrue(os.path.exists(qa_path))
        df_qa = pd.read_csv(qa_path)
        self.assertEqual(df_qa["overall_qa_verdict"].value_counts().to_dict(), {"PASSED_VERIFIED": len(df_qa)})


if __name__ == "__main__":
    unittest.main()
