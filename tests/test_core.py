import unittest
from bs4 import BeautifulSoup
from bcu_bu_scraper import (
    allowed, normalize_url, relevant, col_match,
    NAME_HEADERS, COLLEGE_HEADERS, PROGRAM_HEADERS,
    extract_institutional_html_tables, load_seeds,
    clean_doubled_text, decode_rev_text, STUDENT_COLUMNS, COLLEGE_FIELDS,
)


class CoreTests(unittest.TestCase):
    def test_url_normalization_removes_fragment(self):
        self.assertEqual(normalize_url('https://BCU.AC.IN/a?q=1#page'), 'https://bcu.ac.in/a?q=1')

    def test_official_host_allowlist(self):
        self.assertTrue(allowed('https://bcu.ac.in/index.php/home/convocation'))
        self.assertTrue(allowed('https://buofc.inhawk.com/Views/Notifications.aspx'))
        self.assertTrue(allowed('https://bangaloreuniversity.karnataka.gov.in/'))
        self.assertTrue(allowed('https://bcu.karnataka.gov.in/'))
        self.assertFalse(allowed('https://example.com/student-directory'))
        self.assertFalse(allowed('javascript:alert(1)'))

    def test_default_seed_configuration(self):
        seeds = load_seeds()
        self.assertTrue(any(s["university"] == "BCU" for s in seeds))
        self.assertTrue(any(s["university"] == "BU" for s in seeds))
        self.assertTrue(all(allowed(s["url"]) for s in seeds))

    def test_relevance_terms(self):
        hits = relevant('Announcement of Provisional Rank List', 'https://bcu.ac.in/uploads/rank.pdf')
        self.assertTrue(any('rank' in hit for hit in hits))

    def test_name_header_does_not_confuse_college_name(self):
        self.assertFalse(col_match('College Name', NAME_HEADERS))
        self.assertTrue(col_match('Student Name', NAME_HEADERS))
        self.assertTrue(col_match('Name of the Candidate', NAME_HEADERS))
        self.assertTrue(col_match('Name of Applicant', NAME_HEADERS))

    def test_college_and_programme_headers(self):
        self.assertTrue(col_match('Name of College', COLLEGE_HEADERS))
        self.assertTrue(col_match('Programme of Study', PROGRAM_HEADERS))
        self.assertFalse(col_match('College Code', COLLEGE_HEADERS))

    def test_html_institution_table_is_extracted(self):
        html = '''<table><tr><th>College Name</th><th>Programme</th><th>Sanctioned Intake</th></tr><tr><td>Demo Degree College</td><td>B.Com</td><td>120</td></tr></table>'''
        rows = extract_institutional_html_tables(BeautifulSoup(html, 'html.parser'), 'BU', 'https://buofc.inhawk.com/test', 'Test course intake')
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['institution_name'], 'Demo Degree College')
        self.assertEqual(rows[0]['programme'], 'B.Com')

    def test_html_personal_contact_table_is_skipped(self):
        html = '''<table><tr><th>Student Name</th><th>Mobile</th><th>Email</th><th>College</th></tr><tr><td>Fake Person</td><td>9876543210</td><td>a@example.org</td><td>Demo College</td></tr></table>'''
        rows = extract_institutional_html_tables(BeautifulSoup(html, 'html.parser'), 'BU', 'https://buofc.inhawk.com/test', 'Test page')
        self.assertEqual(rows, [])

    def test_clean_doubled_ocr_text(self):
        self.assertEqual(clean_doubled_text('AAMMRRUUTTHHAA VV..SS..'), 'AMRUTHA V.S.')
        self.assertEqual(clean_doubled_text('PALLAVI S. M.'), 'PALLAVI S. M.')
        self.assertEqual(clean_doubled_text('22AA'), '2A')
        self.assertEqual(clean_doubled_text('66'), '6')

    def test_decode_reversed_pdf_text(self):
        self.assertEqual(decode_rev_text('oN knaR'), 'Rank No')
        self.assertEqual(decode_rev_text('eht fo tnacilppA emaN'), 'Name Applicant of the')

    def test_student_columns_contract(self):
        expected_cols = [
            "full_name", "university", "college_name", "programme", "academic_year",
            "student_status", "graduation_year", "mobile_number", "email_id",
            "academic_source_url", "academic_source_type", "academic_evidence",
            "contact_source_url", "contact_verification_status", "collected_at", "notes",
        ]
        self.assertEqual(STUDENT_COLUMNS, expected_cols)

    def test_college_fields_contract(self):
        self.assertIn("college_name", COLLEGE_FIELDS)
        self.assertIn("university", COLLEGE_FIELDS)
        self.assertIn("academic_year", COLLEGE_FIELDS)
        self.assertIn("source_url", COLLEGE_FIELDS)


if __name__ == '__main__':
    unittest.main()
