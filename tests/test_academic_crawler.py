import csv
from pathlib import Path
import tempfile
import unittest

from prospect_engine.academic_crawler import (
    AcademicCrawler, extract_html_metadata, extract_pdf_metadata, validate_url,
    extract_programmes, extract_years, load_seeds,
)


class AcademicCrawlerTests(unittest.TestCase):
    def test_load_seeds_groups_by_state_and_university_and_normalizes_www_domain(self):
        with tempfile.TemporaryDirectory() as temp:
            seed_path = Path(temp) / "seeds.csv"
            with seed_path.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(
                    handle,
                    fieldnames=["state", "university", "title", "url", "enabled"],
                )
                writer.writeheader()
                writer.writerows([
                    {
                        "state": "Karnataka",
                        "university": "Bengaluru North University",
                        "title": "University home",
                        "url": "https://www.bnu.ac.in/",
                        "enabled": "true",
                    },
                    {
                        "state": "Karnataka",
                        "university": "Bengaluru North University",
                        "title": "Programmes",
                        "url": "https://bnu.ac.in/academics",
                        "enabled": "true",
                    },
                    {
                        "state": "Tamil Nadu",
                        "university": "University of Madras",
                        "title": "University home",
                        "url": "https://www.unom.ac.in/",
                        "enabled": "true",
                    },
                ])

            grouped = load_seeds(seed_path)

        self.assertEqual(
            set(grouped),
            {"karnataka_bengaluru_north_university", "tamil_nadu_university_of_madras"},
        )
        karnataka = grouped["karnataka_bengaluru_north_university"]
        self.assertEqual(karnataka["state"], "Karnataka")
        self.assertEqual(karnataka["institution"], "Bengaluru North University")
        self.assertEqual(karnataka["allowed_domains"], ["bnu.ac.in"])
        self.assertEqual(len(karnataka["seed_urls"]), 2)

    def test_load_seeds_remains_compatible_with_legacy_four_column_csv(self):
        with tempfile.TemporaryDirectory() as temp:
            seed_path = Path(temp) / "legacy.csv"
            seed_path.write_text(
                "university,title,url,enabled\n"
                "BCU,Official portal,https://bcu.ac.in/,true\n",
                encoding="utf-8",
            )
            grouped = load_seeds(seed_path)

        source = grouped["bcu"]
        self.assertEqual(source["state"], "")
        self.assertEqual(source["institution"], "BCU")
        self.assertEqual(source["allowed_domains"], ["bcu.ac.in"])

    def test_extracts_only_programme_and_academic_year_metadata(self):
        html = """
        <html><head><title>City University UG Programmes</title>
        <meta name="description" content="Affiliated colleges and undergraduate degree programmes"></head>
        <body><h1>Undergraduate Programmes</h1>
        <h2>BCA, BBA, B.Com and B.Sc</h2><h3>Academic Year 2026-27</h3>
        <p>Contact: student@example.org, 9876543210</p></body></html>
        """
        row = extract_html_metadata(html, "https://university.example.edu/programmes", "City University")
        self.assertIsNotNone(row)
        self.assertEqual(row["institution"], "City University")
        self.assertIn("BCA", row["programmes"])
        self.assertIn("BBA", row["programmes"])
        self.assertIn("2026-2027", row["academic_years"])
        self.assertNotIn("student@example.org", row["evidence_text"])
        self.assertNotIn("9876543210", row["evidence_text"])

    def test_generic_university_pages_are_not_extracted(self):
        html = """
        <html><head><title>Bangalore University</title></head>
        <body><h1>Welcome to the University</h1>
        <p>Affiliated colleges and higher education information.</p></body></html>
        """
        self.assertIsNone(
            extract_html_metadata(html, "https://university.example.edu/", "Example University")
        )

    def test_extracts_degree_programmes_from_syllabus_link_labels(self):
        html = """
        <html><head><title>UG Syllabus</title></head><body>
        <h1>Undergraduate Syllabus</h1>
        <a href="/bcom.pdf">B.Com - Regular UG Syllabus SEP</a>
        <a href="/bba.pdf">BBA - Business Analytics UG Syllabus SEP</a>
        <a href="/bca.pdf">BCA (AI &amp; ML)</a>
        <a href="/2025.pdf">Academic Year 2025-26</a>
        </body></html>
        """
        row = extract_html_metadata(
            html, "https://university.example.edu/academics/ug-syllabus", "Example University"
        )
        self.assertIsNotNone(row)
        self.assertEqual(row["programmes"], ["BBA", "BCA", "BCom"])
        self.assertEqual(row["academic_years"], ["2025-2026"])
        self.assertEqual(row["document_type"], "programme_catalogue")

    def test_syllabus_page_is_not_misclassified_as_affiliated_college_directory(self):
        html = """
        <html><head><title>UG Syllabus</title>
        <meta name="description" content="Affiliated colleges and undergraduate degree programmes"></head>
        <body><h1>U.G Syllabus</h1>
        <a href="/bcom.pdf">B.Com Regular UG Syllabus SEP</a>
        <a href="/bba.pdf">BBA Regular UG Syllabus SEP</a>
        <h2>SEP Syllabus from Academic Year 2024-2025 onwards</h2>
        </body></html>
        """
        row = extract_html_metadata(
            html, "https://university.example.edu/index.php/academics/ug_syllabus", "Example University"
        )
        self.assertIsNotNone(row)
        self.assertEqual(row["document_type"], "programme_catalogue")
        self.assertEqual(row["academic_years"], ["2024-2025"])

    def test_annual_budget_and_disclosure_years_are_not_academic_years(self):
        budget = """
        <html><head><title>Annual Budget 2024-25</title></head>
        <body><h1>University Annual Budget</h1>
        <a href="/budget-2024.pdf">2024-25</a></body></html>
        """
        disclosure = """
        <html><head><title>Mandatory Disclosure</title></head>
        <body><h1>Mandatory Disclosure</h1>
        <a href="/report-2023.pdf">2023-24</a>
        <a href="/report-2026.pdf">2026-27</a></body></html>
        """
        self.assertIsNone(extract_html_metadata(
            budget, "https://university.example.edu/340/annual-budget/en", "Example University"
        ))
        self.assertIsNone(extract_html_metadata(
            disclosure, "https://university.example.edu/administration/mandatory_disclosure",
            "Example University"
        ))

    def test_academic_calendar_can_use_bare_year_link_labels(self):
        html = """
        <html><head><title>Academic Calendar</title></head><body>
        <h1>Academic Calendar</h1>
        <a href="/calendar-2022.pdf">2022-23</a>
        <a href="/calendar-2023.pdf">2023-24</a>
        </body></html>
        """
        row = extract_html_metadata(
            html, "https://university.example.edu/456/academic-calendar/en", "Example University"
        )
        self.assertIsNotNone(row)
        self.assertEqual(row["document_type"], "academic_calendar")
        self.assertEqual(row["academic_years"], ["2022-2023", "2023-2024"])


    def test_mission_and_recruitment_pages_are_not_academic_year_evidence(self):
        mission = """
        <html><head><title>Mission and Vision</title></head><body>
        <main><h1>Academic Year 2025-2026</h1>
        <p>Our mission is to support educational excellence.</p></main>
        </body></html>
        """
        recruitment = """
        <html><head><title>Recruitment Notification</title></head><body>
        <main><h1>Academic Year 2026-2031</h1>
        <p>Recruitment for administrative positions.</p></main>
        </body></html>
        """
        self.assertIsNone(extract_html_metadata(
            mission,
            "https://university.example.edu/about-us/mission-vision.html",
            "Example University",
        ))
        self.assertIsNone(extract_html_metadata(
            recruitment,
            "https://university.example.edu/ANGRU/Recruitment_Notification_2021.aspx",
            "Example University",
        ))

    def test_programme_detail_does_not_import_other_degree_links(self):
        html = """
        <html><head><title>B.Sc. Psychology (Hons)</title></head><body>
        <main><h1>B.Sc. Psychology (Hons)</h1>
        <a href="/bba">BBA</a>
        <a href="/bca">BCA</a>
        <a href="/bcom">B.Com</a>
        </main></body></html>
        """
        row = extract_html_metadata(
            html,
            "https://university.example.edu/program/b-sc-psychology-hons/",
            "Example University",
        )
        self.assertIsNotNone(row)
        self.assertEqual(row["programmes"], ["BSc"])

    def test_law_college_page_is_not_misclassified_as_affiliated_directory(self):
        html = """
        <html><head><title>University Law College</title></head>
        <body><h1>University Law College</h1>
        <p>Annual report 2024-25</p></body></html>
        """
        self.assertIsNone(extract_html_metadata(
            html, "https://university.example.edu/291/university-law-college/en",
            "Example University"
        ))

    def test_ignores_global_navigation_when_extracting_academic_metadata(self):
        html = """
        <html><head><title>Internal Quality Assurance Cell</title></head><body>
        <nav><a href="/ug-syllabus">Under Graduate Syllabus</a>
             <a href="/academic-calendar">Academic Calendar</a></nav>
        <main><h1>Internal Quality Assurance Cell</h1>
        <h2>AQAR Reports</h2>
        <a href="/aqar-2016.pdf">AQAR 2016-17</a>
        <a href="/aqar-2020.pdf">AQAR 2020-21</a></main>
        </body></html>
        """
        self.assertIsNone(extract_html_metadata(
            html, "https://university.example.edu/392/internal-quality-assurance-cell/en",
            "Example University"
        ))

    def test_academic_calendar_spelling_variant_is_classified_correctly(self):
        html = """
        <html><head><title>Academic Calender</title></head><body>
        <main><h1>PG Calendar of Events</h1>
        <a href="/mba.pdf">Calendar of Events for MBA Programme for the Academic year 2022-23</a>
        </main></body></html>
        """
        row = extract_html_metadata(
            html, "https://university.example.edu/456/academic-calender/en", "Example University"
        )
        self.assertIsNotNone(row)
        self.assertEqual(row["academic_years"], ["2022-2023"])
        self.assertEqual(row["document_type"], "postgraduate_academic_calendar")

    def test_syllabus_link_labels_inside_main_are_retained(self):
        html = """
        <html><head><title>UG Syllabus</title></head><body>
        <nav><a href="/menu">BCA menu item</a></nav>
        <main><h1>Under Graduate Syllabus</h1>
        <a href="/bcom.pdf">B.Com Regular UG Syllabus SEP</a>
        <a href="/bba.pdf">BBA Regular UG Syllabus SEP</a></main>
        </body></html>
        """
        row = extract_html_metadata(
            html, "https://university.example.edu/462/under-graduate-syllabus/en", "Example University"
        )
        self.assertIsNotNone(row)
        self.assertEqual(row["programmes"], ["BBA", "BCom"])

    def test_does_not_persist_personal_link_labels(self):
        html = """
        <html><head><title>UG Syllabus</title></head><body>
        <a href="/personal-profile">Aarav Sharma - BCA syllabus coordinator</a>
        <a href="/bba.pdf">BBA syllabus 2025-26</a>
        </body></html>
        """
        row = extract_html_metadata(
            html, "https://university.example.edu/academics/ug-syllabus", "Example University"
        )
        self.assertIsNotNone(row)
        self.assertNotIn("Aarav Sharma", row["title"])
        self.assertNotIn("Aarav Sharma", row["evidence_text"])
        self.assertNotIn("Aarav Sharma", " ".join(row["headings"]))

    def test_skips_merit_and_individual_student_result_pages(self):
        html = "<html><title>Final Merit List</title><h1>Candidate Name and Roll No.</h1></html>"
        self.assertIsNone(extract_html_metadata(html, "https://university.example.edu/merit-list"))

    def test_does_not_persist_individual_names_from_structural_titles(self):
        html = "<html><head><title>Rahul Sharma BCA Course Notice</title></head><body><h1>BCA course 2026-27</h1></body></html>"
        row = extract_html_metadata(html, "https://university.example.edu/courses", "City University")
        self.assertIsNotNone(row)
        self.assertNotIn("Rahul Sharma", row["title"])
        self.assertNotIn("Rahul Sharma", row["evidence_text"])
        self.assertNotIn("Rahul Sharma", " ".join(row["headings"]))

    def test_programme_and_year_rules_are_deterministic(self):
        self.assertEqual(extract_programmes("Bachelor of Commerce, BCA and B.Sc."), ["BCA", "BCom", "BSc"])
        self.assertEqual(extract_years("Academic Year 2025-26 and 2026/27"), ["2025-2026", "2026-2027"])

    def test_robots_rules_are_checked_for_each_url_path(self):
        class FakeResponse:
            status_code = 200
            text = "User-agent: *\nDisallow: /private/\n"

        class FakeSession:
            def __init__(self):
                self.calls = 0
            def get(self, *args, **kwargs):
                self.calls += 1
                return FakeResponse()

        session = FakeSession()
        crawler = AcademicCrawler(
            {"source_id": "test", "institution": "Example University",
             "allowed_domains": ["university.example.edu"]},
            session=session, resolve_dns=False, enforce_robots=True,
        )
        self.assertFalse(crawler._robots_allowed("https://university.example.edu/private/results.pdf"))
        self.assertTrue(crawler._robots_allowed("https://university.example.edu/programmes"))
        self.assertTrue(crawler._robots_allowed("https://university.example.edu/public.pdf"))
        self.assertEqual(session.calls, 1)

    def test_url_allowlist_rejects_external_and_non_http_urls(self):
        self.assertTrue(validate_url("https://sub.example.edu/programmes", ["example.edu"], resolve_dns=False))
        self.assertFalse(validate_url("https://other.edu/programmes", ["example.edu"], resolve_dns=False))
        self.assertFalse(validate_url("file:///C:/private.pdf", ["example.edu"], resolve_dns=False))
        self.assertFalse(validate_url("http://127.0.0.1/admin", ["127.0.0.1"], resolve_dns=False))

    def test_extract_html_metadata_handles_tag_with_attrs_none(self):
        from bs4 import BeautifulSoup as RealBeautifulSoup
        from unittest.mock import patch

        html = """
        <html><head><title>UG Syllabus</title></head><body>
        <main><h1>Under Graduate Syllabus</h1>
        <div class="sidebar">Navigation block</div>
        <a href="/bcom.pdf">B.Com Regular UG Syllabus</a>
        </main></body></html>
        """

        def parse_with_malformed_tag(markup, parser):
            parsed = RealBeautifulSoup(markup, parser)
            malformed = parsed.find("div")
            if malformed is not None:
                malformed.attrs = None
            return parsed

        with patch(
            "prospect_engine.academic_crawler.BeautifulSoup",
            side_effect=parse_with_malformed_tag,
        ):
            row = extract_html_metadata(
                html,
                "https://university.example.edu/academics/ug-syllabus",
                "Example University",
            )

        self.assertIsNotNone(row)
        self.assertIn("BCom", row["programmes"])

    def test_one_metadata_parser_error_does_not_abort_remaining_urls(self):
        class FaultInjectingCrawler(AcademicCrawler):
            def _fetch(self, url):
                return b"<html><body><main><h1>UG Syllabus</h1></main></body></html>", "text/html", url

            def _metadata(self, content, content_type, url):
                if url.endswith("/bad"):
                    raise ValueError("simulated malformed page")
                return {
                    "document_type": "programme_catalogue",
                    "title": "Example University academic page",
                    "headings": ["Degree programmes: BCA"],
                    "programmes": ["BCA"],
                    "academic_years": [],
                }

        crawler = FaultInjectingCrawler(
            {
                "source_id": "test",
                "institution": "Example University",
                "allowed_domains": ["university.example.edu"],
            },
            max_pages=5,
            max_depth=0,
            resolve_dns=False,
            enforce_robots=False,
        )
        results = crawler.crawl([
            "https://university.example.edu/bad",
            "https://university.example.edu/good",
        ])

        self.assertEqual([item.status for item in results], [
            "metadata_error", "metadata_extracted"
        ])
        self.assertIn("ValueError", results[0].notes)

    def test_affiliated_directory_exports_only_college_names_and_website_links(self):
        crawler = AcademicCrawler(
            {
                "source_id": "kerala_university",
                "state": "Kerala",
                "institution": "University of Kerala",
                "allowed_domains": ["keralauniversity.ac.in"],
            },
            resolve_dns=False,
            enforce_robots=False,
        )
        html = b"""
        <html><head><title>List of Affiliated Colleges</title></head><body>
        <main><h1>Affiliated Colleges</h1>
        <a href="https://www.example-college.ac.in/">Example College of Arts and Science</a>
        <a href="https://www.example-institute.edu.in/">Example Institute of Management</a>
        <a href="mailto:placement@example-college.ac.in">placement@example-college.ac.in</a>
        <a href="/about">About</a>
        </main></body></html>
        """

        crawler._collect_institution_links(
            html,
            "https://keralauniversity.ac.in/affiliated-colleges",
        )

        self.assertEqual(len(crawler.discovered_institutions), 2)
        first = crawler.discovered_institutions[0]
        self.assertEqual(first.state, "Kerala")
        self.assertEqual(first.affiliating_university, "University of Kerala")
        self.assertEqual(first.college_name, "Example College of Arts and Science")
        self.assertEqual(first.college_url, "https://www.example-college.ac.in/")
        self.assertFalse(hasattr(first, "email"))
        self.assertFalse(hasattr(first, "mobile_number"))

    def test_constituent_college_directory_is_supported(self):
        crawler = AcademicCrawler(
            {
                "source_id": "cluster_university_kurnool",
                "state": "Andhra Pradesh",
                "institution": "Cluster University Kurnool",
                "allowed_domains": ["cuklap.ac.in"],
            },
            resolve_dns=False,
            enforce_robots=False,
        )
        html = b"""
        <html><head><title>Constituent Colleges</title></head><body>
        <main><h1>Our Constituent Colleges</h1>
        <a href="https://college-one.example.ac.in/">Government College for Men</a>
        <a href="https://college-two.example.ac.in/">KVR Government College for Women</a>
        </main></body></html>
        """
        crawler._collect_institution_links(
            html,
            "https://cuklap.ac.in/home/Constituent_Colleges",
        )
        self.assertEqual(len(crawler.discovered_institutions), 2)
        self.assertEqual(crawler.discovered_institutions[0].state, "Andhra Pradesh")


    def test_homepage_heading_does_not_make_whole_homepage_a_directory(self):
        crawler = AcademicCrawler(
            {
                "source_id": "annamalai_university",
                "state": "Tamil Nadu",
                "institution": "Annamalai University",
                "allowed_domains": ["annamalaiuniversity.ac.in"],
            },
            resolve_dns=False,
            enforce_robots=False,
        )
        html = b"""
        <html><head><title>Annamalai University</title></head><body>
          <main><h1>Affiliated Colleges</h1>
            <a href="https://fake-college.example.edu/">Example Arts College</a>
          </main>
        </body></html>
        """
        crawler._collect_institution_links(
            html,
            "https://www.annamalaiuniversity.ac.in/",
        )
        self.assertEqual(crawler.discovered_institutions, [])

    def test_domain_only_accessibility_resource_links_are_not_colleges(self):
        crawler = AcademicCrawler(
            {
                "source_id": "bengaluru_city_university",
                "state": "Karnataka",
                "institution": "Bengaluru City University",
                "allowed_domains": ["bcu.karnataka.gov.in"],
            },
            resolve_dns=False,
            enforce_robots=False,
        )
        html = b"""
        <html><head><title>List of Affiliated Colleges</title></head><body>
          <main><h1>Affiliated Colleges</h1>
            <a href="https://www.nvda-project.org/">http://www.nvda-project.org/</a>
            <a href="https://www.freedomscientific.com/">http://www.freedomscientific.com</a>
            <a href="https://www.gwmicro.com/">http://www.gwmicro.com/</a>
            <a href="https://www.satogo.com/">http://www.satogo.com/</a>
            <a href="https://webinsight.cs.washington.edu/">webinsight.cs.washington.edu</a>
          </main>
        </body></html>
        """
        crawler._collect_institution_links(
            html,
            "https://bcu.karnataka.gov.in/26/affiliated-colleges/en",
        )
        self.assertEqual(crawler.discovered_institutions, [])

    def test_directory_extractor_ignores_embedded_navigation_and_non_directory_pages(self):
        crawler = AcademicCrawler(
            {
                "source_id": "example_university",
                "state": "Karnataka",
                "institution": "Example University",
                "allowed_domains": ["university.example.edu"],
            },
            resolve_dns=False,
            enforce_robots=False,
        )
        html = b"""
        <html><head><title>Campus Infrastructure</title></head><body>
          <main>
            <div class="sidebar">
              <h2>Affiliated Colleges</h2>
              <a href="https://fake-college.example.edu/">Fake College</a>
              <a href="/registrar">Registrar</a>
            </div>
            <h1>Campus Infrastructure</h1>
            <a href="https://another-college.example.edu/">Another College</a>
          </main>
        </body></html>
        """
        crawler._collect_institution_links(
            html,
            "https://university.example.edu/infrastructure",
        )
        self.assertEqual(crawler.discovered_institutions, [])

    def test_directory_extracts_card_heading_when_link_label_is_know_more(self):
        crawler = AcademicCrawler(
            {
                "source_id": "tnau",
                "state": "Tamil Nadu",
                "institution": "Tamil Nadu Agricultural University",
                "allowed_domains": ["tnau.ac.in"],
            },
            resolve_dns=False,
            enforce_robots=False,
        )
        html = b"""
        <html><head><title>Constituent Colleges</title></head><body>
          <main><h1>Constituent Colleges</h1>
            <div class="college-card">
              <h3>Agricultural College and Research Institute, Coimbatore</h3>
              <a href="/site/acri-coimbatore/">Know More</a>
            </div>
          </main>
        </body></html>
        """
        crawler._collect_institution_links(
            html,
            "https://tnau.ac.in/constituent-colleges/",
        )
        self.assertEqual(len(crawler.discovered_institutions), 1)
        self.assertEqual(
            crawler.discovered_institutions[0].college_name,
            "Agricultural College and Research Institute, Coimbatore",
        )
        self.assertEqual(
            crawler.discovered_institutions[0].college_url,
            "https://tnau.ac.in/site/acri-coimbatore/",
        )

    def test_directory_export_deduplicates_same_site_and_prefers_named_college(self):
        from prospect_engine.academic_crawler import (
            InstitutionDirectoryEntry,
            write_institution_directory,
        )

        entries = [
            InstitutionDirectoryEntry(
                source_id="kerala",
                state="Kerala",
                affiliating_university="University of Kerala",
                college_name="www.examplecollege.ac.in",
                college_url="http://www.examplecollege.ac.in/",
                source_page_url="https://keralauniversity.ac.in/affiliated-colleges",
                discovered_at="2026-12-08T00:00:00+00:00",
            ),
            InstitutionDirectoryEntry(
                source_id="kerala",
                state="Kerala",
                affiliating_university="University of Kerala",
                college_name="Example College of Arts and Science",
                college_url="https://examplecollege.ac.in",
                source_page_url="https://keralauniversity.ac.in/affiliated-colleges",
                discovered_at="2026-12-08T00:01:00+00:00",
            ),
        ]
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "institution_directory.csv"
            written_count = write_institution_directory(output, entries)
            with output.open(encoding="utf-8-sig", newline="") as handle:
                rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["college_name"], "Example College of Arts and Science")
        self.assertEqual(written_count, 1)

    def test_repository_seed_registry_covers_all_four_southern_states(self):
        seed_path = Path(__file__).resolve().parent.parent / "config" / "source_seeds.csv"
        grouped = load_seeds(seed_path)
        states = {source["state"] for source in grouped.values()}
        self.assertEqual(
            states,
            {"Karnataka", "Tamil Nadu", "Kerala", "Andhra Pradesh"},
        )
        urls = [
            url
            for source in grouped.values()
            for url in source["seed_urls"]
        ]
        self.assertTrue(any("affiliated-colleges" in url.lower() for url in urls))
        self.assertTrue(any("constituent_colleges" in url.lower() for url in urls))
        self.assertGreaterEqual(len(urls), 110)

    def test_non_directory_page_does_not_emit_institution_links(self):
        crawler = AcademicCrawler(
            {
                "source_id": "example",
                "state": "Tamil Nadu",
                "institution": "Example University",
                "allowed_domains": ["university.example.edu"],
            },
            resolve_dns=False,
            enforce_robots=False,
        )
        crawler._collect_institution_links(
            b"<html><head><title>UG Courses</title></head><body><a href='https://college.edu'>College Link</a></body></html>",
            "https://university.example.edu/ug-courses",
        )
        self.assertEqual(crawler.discovered_institutions, [])

    def test_skips_font_and_archive_assets_without_fetching(self):
        class FakeSession:
            def __init__(self):
                self.calls = 0
            def get(self, *args, **kwargs):
                self.calls += 1
                raise AssertionError("asset URL should not be fetched")

        session = FakeSession()
        crawler = AcademicCrawler(
            {"source_id": "test", "institution": "Example University",
             "allowed_domains": ["university.example.edu"]},
            session=session, resolve_dns=False, enforce_robots=False,
        )
        results = crawler.crawl([
            "https://university.example.edu/zip/kannada-fonts.zip",
            "https://university.example.edu/assets/fonts/example.woff2",
        ])
        self.assertEqual(session.calls, 0)
        self.assertEqual(len(results), 2)
        self.assertTrue(all(row.status == "skipped_non_document_asset" for row in results))

    def test_crawl_reports_fetched_pages_without_metadata(self):
        class FakeResponse:
            status_code = 200
            headers = {"Content-Type": "text/html; charset=utf-8"}
            content = b"<html><title>Example University</title><h1>Welcome</h1></html>"

        class FakeSession:
            def get(self, *args, **kwargs):
                return FakeResponse()

        crawler = AcademicCrawler(
            {"source_id": "test", "institution": "Example University",
             "allowed_domains": ["university.example.edu"]},
            session=FakeSession(), resolve_dns=False, enforce_robots=False,
        )
        results = crawler.crawl(["https://university.example.edu/"])
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].status, "fetched_no_relevant_metadata")
        self.assertIn("no degree programme", results[0].notes.lower())


if __name__ == "__main__":
    unittest.main()
