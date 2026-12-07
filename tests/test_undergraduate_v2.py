"""
Unit tests for Undergraduate v2 scraper and data quality validation.
"""
import unittest
import os
import pandas as pd
from bcu_bu_ug_scraper import (
    UG_STUDENT_COLUMNS,
    QA_REPORT_COLUMNS,
    REJECTED_COLUMNS,
    is_clean_student_name,
)


def _resolve_v2_path(rel_path: str) -> str:
    if os.path.exists(rel_path):
        return rel_path
    arch_path = rel_path.replace("output/undergraduate_v2", "archive/historical_outputs/undergraduate_v2")
    return arch_path if os.path.exists(arch_path) else rel_path


class UndergraduateV2Tests(unittest.TestCase):
    def test_name_validation(self):
        """Verify name validation rejects headers, codes, and noise."""
        self.assertTrue(is_clean_student_name("Likith Kumar"))
        self.assertTrue(is_clean_student_name("Zaiba Khanum"))
        self.assertFalse(is_clean_student_name(""))
        self.assertFalse(is_clean_student_name("3A"))
        self.assertFalse(is_clean_student_name("Cat-1"))
        self.assertFalse(is_clean_student_name("SL NO"))
        self.assertFalse(is_clean_student_name("NAME OF CANDIDATE"))
        self.assertFalse(is_clean_student_name("Bangalore University"))

    def test_schema_and_zero_synthetic_contacts(self):
        """Validate exported undergraduate sample CSV structure and verify zero synthetic contacts."""
        sample_path = _resolve_v2_path("output/undergraduate_v2/student_sample_50_UG.csv")
        if not os.path.exists(sample_path):
            self.skipTest(f"{sample_path} not found")

        df = pd.read_csv(sample_path)
        self.assertEqual(list(df.columns), UG_STUDENT_COLUMNS)
        self.assertLessEqual(len(df), 50)
        self.assertEqual(len(df), 50)

        # Check programmes are strictly UG
        allowed_programmes = {
            "Bachelor of Science (B.Sc)",
            "Bachelor of Commerce (B.Com)",
            "Bachelor of Business Administration (BBA)",
            "Bachelor of Arts (B.A.)",
            "Bachelor of Computer Applications (BCA)",
        }
        for prog in df["programme"].dropna():
            self.assertIn(prog, allowed_programmes)
        for level in df["programme_level"]:
            self.assertEqual(level, "Undergraduate")

        # Zero synthetic contacts
        mobile_non_null = df["mobile_number"].dropna().tolist()
        email_non_null = df["email_id"].dropna().tolist()
        self.assertEqual(len(mobile_non_null), 0, "No synthetic phone numbers permitted!")
        self.assertEqual(len(email_non_null), 0, "No synthetic email addresses permitted!")

        for status in df["contact_verification_status"]:
            self.assertEqual(status, "Contact unavailable")

    def test_qa_report_verdict(self):
        """Verify row-level QA report."""
        qa_path = _resolve_v2_path("output/undergraduate_v2/row_level_qa_report.csv")
        if not os.path.exists(qa_path):
            self.skipTest(f"{qa_path} not found")

        df_qa = pd.read_csv(qa_path)
        self.assertGreater(len(df_qa), 0)
        self.assertEqual(list(df_qa.columns), QA_REPORT_COLUMNS)
        for verdict in df_qa["overall_qa_verdict"]:
            self.assertEqual(verdict, "PASSED_VERIFIED")

    def test_rejected_records_schema(self):
        """Verify rejected records file structure and reasons."""
        rej_path = _resolve_v2_path("output/undergraduate_v2/rejected_records.csv")
        if not os.path.exists(rej_path):
            self.skipTest(f"{rej_path} not found")

        df_rej = pd.read_csv(rej_path)
        self.assertGreater(len(df_rej), 0)
        self.assertEqual(list(df_rej.columns), REJECTED_COLUMNS)
        for reason in df_rej["rejection_reason"]:
            self.assertTrue(len(str(reason)) > 0)


if __name__ == "__main__":
    unittest.main()
