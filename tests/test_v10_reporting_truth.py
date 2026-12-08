"""Regression tests for truthful V10 run reporting."""
import unittest

from bcu_bu_v10_pipeline import (
    count_source_documents_represented,
    generate_source_inventory,
)


class TestV10ReportingTruth(unittest.TestCase):
    def test_source_inventory_does_not_claim_unfetched_urls_were_accessed(self):
        inventory = generate_source_inventory()
        self.assertGreater(len(inventory), 0)
        self.assertTrue(
            all(row["access_status"] == "DISCOVERED_NOT_FETCHED" for row in inventory)
        )
        self.assertFalse(
            any("ACCESSIBLE" in row["access_status"] for row in inventory)
        )

    def test_document_count_uses_distinct_nonempty_source_labels(self):
        rows = [
            {"source_document": "BU Economics Merit List"},
            {"source_document": "bu economics merit list"},
            {"source_document": "BCU Commerce Merit List"},
            {"source_document": ""},
            {"source_document": None},
        ]
        self.assertEqual(count_source_documents_represented(rows), 2)

    def test_document_count_handles_empty_input(self):
        self.assertEqual(count_source_documents_represented([]), 0)


if __name__ == "__main__":
    unittest.main()
