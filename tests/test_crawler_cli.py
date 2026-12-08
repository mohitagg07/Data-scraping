"""Regression tests for the regional college-site crawl and contact export gates."""
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from prospect_engine import crawler_cli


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
