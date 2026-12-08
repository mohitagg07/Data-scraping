"""Regression tests for the regional college-site crawl and contact export gates."""
import csv
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from prospect_engine import crawler_cli
from prospect_engine.academic_crawler import InstitutionDirectoryEntry


class FakeCrawler:
    created = []

    def __init__(self, source, max_pages, max_depth, groq_extractor=None):
        self.source = source
        self.max_pages = max_pages
        self.max_depth = max_depth
        FakeCrawler.created.append(self)

    def crawl(self, urls):
        return [
            SimpleNamespace(
                source_id=self.source["source_id"],
                state=self.source["state"],
                status="metadata_extracted",
            )
        ]


class CollegeSiteCrawlTests(unittest.TestCase):
    def setUp(self):
        FakeCrawler.created = []


    def test_run_report_directory_count_matches_exported_csv_rows(self):
        entries = [
            InstitutionDirectoryEntry(
                source_id="example",
                state="Tamil Nadu",
                affiliating_university="Example University",
                college_name="Example College of Arts and Science",
                college_url="https://www.example-college.ac.in/",
                source_page_url="https://example.edu/affiliated-colleges",
                discovered_at="2026-12-08T00:00:00+00:00",
            ),
            InstitutionDirectoryEntry(
                source_id="example",
                state="Tamil Nadu",
                affiliating_university="Example University",
                college_name="www.example-college.ac.in",
                college_url="http://www.example-college.ac.in",
                source_page_url="https://example.edu/affiliated-colleges",
                discovered_at="2026-12-08T00:01:00+00:00",
            ),
        ]

        class MainCrawler:
            def __init__(self, source, max_pages, max_depth, groq_extractor=None):
                self.discovered_institutions = entries

            def crawl(self, urls):
                return []

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            seeds = root / "seeds.csv"
            seeds.write_text(
                "university,title,url,enabled\\n"
                "Example University,Home,https://example.edu/,true\\n",
                encoding="utf-8",
            )
            output_dir = root / "output"
            with patch.object(crawler_cli, "AcademicCrawler", MainCrawler), patch.object(
                crawler_cli,
                "crawl_discovered_college_sites",
                return_value=([], {
                    "directory_sites_discovered": 1,
                    "college_sites_selected": 0,
                    "college_sites_fetched_or_attempted": 0,
                    "college_pages_budgeted": 0,
                    "college_pages_considered": 0,
                    "college_pages_fetched": 0,
                    "college_metadata_extracted": 0,
                    "college_sites_rejected_by_url_policy": 0,
                    "college_by_state": {},
                }),
            ), redirect_stdout(io.StringIO()):
                exit_code = crawler_cli.main([
                    "--seeds", str(seeds),
                    "--output-dir", str(output_dir),
                    "--max-pages", "1",
                    "--max-total-pages", "1",
                    "--max-college-sites", "0",
                ])

            with (output_dir / "run_report.json").open(encoding="utf-8") as handle:
                report = json.load(handle)
            with (output_dir / "institution_directory.csv").open(
                encoding="utf-8-sig", newline=""
            ) as handle:
                exported_rows = list(csv.DictReader(handle))

        self.assertEqual(exit_code, 0)
        self.assertEqual(len(exported_rows), 1)
        self.assertEqual(report["institution_directory_records"], len(exported_rows))

    @patch.object(crawler_cli, "validate_url", return_value=True)
    @patch.object(crawler_cli, "AcademicCrawler", FakeCrawler)
    def test_sites_are_deduplicated_fairly_across_states_and_budgeted(self, _validate):
        entries = [
            SimpleNamespace(state="Karnataka", college_name="A College", college_url="https://a.ac.in/"),
            SimpleNamespace(state="Karnataka", college_name="A College Duplicate", college_url="https://www.a.ac.in/"),
            SimpleNamespace(state="Karnataka", college_name="B College", college_url="https://b.ac.in/"),
            SimpleNamespace(state="Tamil Nadu", college_name="C College", college_url="https://c.ac.in/"),
            SimpleNamespace(state="Kerala", college_name="D College", college_url="https://d.ac.in/"),
        ]
        results, summary = crawler_cli.crawl_discovered_college_sites(
            entries,
            max_sites=3,
            max_pages_per_site=2,
            max_total_pages=5,
        )

        self.assertEqual(len(FakeCrawler.created), 3)
        self.assertEqual(len(results), 3)
        self.assertEqual(summary["directory_sites_discovered"], 4)
        self.assertEqual(summary["college_sites_selected"], 3)
        self.assertEqual(summary["college_pages_budgeted"], 5)
        self.assertEqual(
            {crawler.source["state"] for crawler in FakeCrawler.created},
            {"Karnataka", "Tamil Nadu", "Kerala"},
        )
        self.assertEqual(
            sorted(crawler.max_pages for crawler in FakeCrawler.created),
            [1, 2, 2],
        )

    @patch.object(crawler_cli, "validate_url", return_value=True)
    @patch.object(crawler_cli, "AcademicCrawler", FakeCrawler)
    def test_distinct_constituent_college_paths_on_same_host_are_preserved(self, _validate):
        entries = [
            SimpleNamespace(
                state="Tamil Nadu",
                college_name="Agricultural College, Coimbatore",
                college_url="https://tnau.ac.in/site/acri-coimbatore/",
            ),
            SimpleNamespace(
                state="Tamil Nadu",
                college_name="Horticultural College, Coimbatore",
                college_url="https://www.tnau.ac.in/site/hcri-coimbatore",
            ),
            SimpleNamespace(
                state="Tamil Nadu",
                college_name="Agricultural College Duplicate",
                college_url="http://tnau.ac.in/site/acri-coimbatore",
            ),
        ]
        selected = crawler_cli._round_robin_institutions(entries)
        self.assertEqual(len(selected), 2)
        self.assertEqual(
            {entry.college_url.rstrip("/").split("/")[-1] for _, entry in selected},
            {"acri-coimbatore", "hcri-coimbatore"},
        )

    @patch.object(crawler_cli, "validate_url", return_value=False)
    @patch.object(crawler_cli, "AcademicCrawler", FakeCrawler)
    def test_invalid_or_private_site_urls_are_not_fetched(self, _validate):
        entries = [
            SimpleNamespace(state="Andhra Pradesh", college_name="Bad College", college_url="http://127.0.0.1/admin"),
        ]
        results, summary = crawler_cli.crawl_discovered_college_sites(
            entries,
            max_sites=5,
            max_pages_per_site=2,
            max_total_pages=10,
        )
        self.assertEqual(results, [])
        self.assertEqual(FakeCrawler.created, [])
        self.assertEqual(summary["college_sites_rejected_by_url_policy"], 1)


if __name__ == "__main__":
    unittest.main()
