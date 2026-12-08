"""Command line entry point for public academic metadata crawling."""
from __future__ import annotations

import argparse
import json
import logging
from collections import Counter, defaultdict
from pathlib import Path

from .academic_crawler import (
    AcademicCrawler, load_seeds, write_results, write_institution_directory,
)
from .groq_extractor import GroqMetadataExtractor


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Crawl configured public academic pages/PDFs for non-personal programme metadata."
    )
    parser.add_argument("--seeds", default="config/source_seeds.csv")
    parser.add_argument("--output-dir", default="output/academic_research")
    parser.add_argument(
        "--max-pages", type=int, default=40,
        help="Maximum URLs visited per university/source (before the global budget).",
    )
    parser.add_argument(
        "--max-total-pages", type=int, default=1800,
        help="Global URL-visit budget shared fairly across configured universities.",
    )
    parser.add_argument("--max-depth", type=int, default=2)
    parser.add_argument("--use-groq", action="store_true")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    seed_path = Path(args.seeds).resolve()
    if not seed_path.exists():
        parser.error(f"Seed file not found: {seed_path}")

    groq = GroqMetadataExtractor() if args.use_groq else None
    grouped = load_seeds(seed_path)
    if args.max_pages < 1 or args.max_total_pages < 1:
        parser.error("--max-pages and --max-total-pages must both be positive integers.")
    results = []
    institution_entries = []
    source_items = list(grouped.items())
    source_count = len(source_items)
    if source_count and args.max_total_pages < source_count:
        parser.error(
            f"--max-total-pages must be at least the {source_count} configured university sources "
            "so every source receives a crawl budget."
        )

    # Allocate the global budget evenly. This prevents the first few universities
    # from consuming the entire crawl while later states receive no coverage.
    base_budget, remainder = divmod(args.max_total_pages, max(1, source_count))
    allocated_total = 0
    for index, (source_id, source) in enumerate(source_items):
        per_source_budget = min(
            args.max_pages,
            base_budget + (1 if index < remainder else 0),
        )
        allocated_total += per_source_budget
        logging.info(
            "Crawling %s | state=%s (%d seeds, budget=%d, domains=%s)",
            source_id,
            source.get("state") or "unspecified",
            len(source["seed_urls"]),
            per_source_budget,
            ",".join(source["allowed_domains"]),
        )
        crawler = AcademicCrawler(
            source,
            max_pages=per_source_budget,
            max_depth=args.max_depth,
            groq_extractor=groq,
        )
        results.extend(crawler.crawl(source["seed_urls"]))
        institution_entries.extend(crawler.discovered_institutions)

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    write_results(output_dir / "academic_sources.csv", results)
    write_institution_directory(
        output_dir / "institution_directory.csv", institution_entries
    )

    status_counts = Counter(result.status for result in results)
    source_counts: dict[str, Counter] = defaultdict(Counter)
    state_counts: dict[str, Counter] = defaultdict(Counter)
    for result in results:
        source_counts[result.source_id][result.status] += 1
        state_counts[result.state or "unspecified"][result.status] += 1

    summary = {
        "sources_configured": len(grouped),
        "states_configured": sorted({
            str(source.get("state") or "unspecified")
            for source in grouped.values()
        }),
        "max_pages_per_source": args.max_pages,
        "max_total_pages_budget": args.max_total_pages,
        "allocated_page_budget": allocated_total,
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
        "by_state": {
            state: dict(counts)
            for state, counts in sorted(state_counts.items())
        },
        "by_source": {
            source_id: dict(counts)
            for source_id, counts in sorted(source_counts.items())
        },
        "institution_directory_records": len({
            (entry.college_name.casefold(), entry.college_url.rstrip("/").casefold())
            for entry in institution_entries
        }),
        "institution_directory_output": str(output_dir / "institution_directory.csv"),
        "personal_names_contacts_or_student_identifiers_collected": 0,
        "output": str(output_dir / "academic_sources.csv"),
    }
    (output_dir / "run_report.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
