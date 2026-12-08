"""Command line entry point for public academic metadata crawling."""
from __future__ import annotations

import argparse
import json
import logging
from collections import Counter, defaultdict
from pathlib import Path

from .academic_crawler import AcademicCrawler, load_seeds, write_results
from .groq_extractor import GroqMetadataExtractor


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Crawl configured public academic pages/PDFs for non-personal programme metadata."
    )
    parser.add_argument("--seeds", default="config/source_seeds.csv")
    parser.add_argument("--output-dir", default="output/academic_research")
    parser.add_argument("--max-pages", type=int, default=80)
    parser.add_argument("--max-depth", type=int, default=2)
    parser.add_argument("--use-groq", action="store_true")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    seed_path = Path(args.seeds).resolve()
    if not seed_path.exists():
        parser.error(f"Seed file not found: {seed_path}")

    groq = GroqMetadataExtractor() if args.use_groq else None
    grouped = load_seeds(seed_path)
    results = []
    for source_id, source in grouped.items():
        logging.info(
            "Crawling %s (%d seeds, domains=%s)",
            source_id,
            len(source["seed_urls"]),
            ",".join(source["allowed_domains"]),
        )
        crawler = AcademicCrawler(
            source,
            max_pages=args.max_pages,
            max_depth=args.max_depth,
            groq_extractor=groq,
        )
        results.extend(crawler.crawl(source["seed_urls"]))

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    write_results(output_dir / "academic_sources.csv", results)

    status_counts = Counter(result.status for result in results)
    source_counts: dict[str, Counter] = defaultdict(Counter)
    for result in results:
        source_counts[result.source_id][result.status] += 1

    summary = {
        "sources_configured": len(grouped),
        "urls_considered": len(results),
        "pages_fetched": (
            status_counts["metadata_extracted"]
            + status_counts["fetched_no_relevant_metadata"]
            + status_counts["metadata_error"]
        ),
        "metadata_extracted": status_counts["metadata_extracted"],
        "fetched_without_relevant_metadata": status_counts["fetched_no_relevant_metadata"],
        "metadata_errors": status_counts["metadata_error"],
        "skipped_or_unavailable": status_counts["skipped_or_unavailable"],
        "skipped_non_document_assets": status_counts["skipped_non_document_asset"],
        "by_source": {
            source_id: dict(counts)
            for source_id, counts in sorted(source_counts.items())
        },
        "personal_names_contacts_or_student_identifiers_collected": 0,
        "output": str(output_dir / "academic_sources.csv"),
    }
    (output_dir / "run_report.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
