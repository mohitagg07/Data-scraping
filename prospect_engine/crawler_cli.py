"""Command line entry point for regional academic metadata crawling."""
from __future__ import annotations

import argparse
import json
import logging
import re
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlparse

from .academic_crawler import (
    AcademicCrawler,
    load_seeds,
    validate_url,
    write_institution_directory,
    write_results,
)
from .groq_extractor import GroqMetadataExtractor


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9_-]+", "_", value.casefold()).strip("_") or "institution"


def _round_robin_institutions(entries):
    """Deduplicate canonical site URLs and interleave states fairly.

    Some universities host multiple constituent-college pages on one domain.
    Those pages must remain distinct; only www/protocol/trailing-slash variants
    of the same host+path are collapsed.
    """
    by_state = defaultdict(list)
    seen_site_urls = set()
    for entry in entries:
        parsed = urlparse(entry.college_url)
        host = (parsed.hostname or "").lower().removeprefix("www.").rstrip(".")
        path = parsed.path.rstrip("/").casefold() or "/"
        if not host:
            continue
        site_key = (host, path, parsed.query)
        if site_key in seen_site_urls:
            continue
        seen_site_urls.add(site_key)
        by_state[entry.state or "unspecified"].append((host, entry))

    for state in by_state:
        by_state[state].sort(
            key=lambda item: (
                item[1].college_name.casefold(),
                item[0],
                urlparse(item[1].college_url).path.casefold(),
            )
        )

    selected = []
    states = sorted(by_state)
    index = 0
    while True:
        added = False
        for state in states:
            if index < len(by_state[state]):
                selected.append(by_state[state][index])
                added = True
        if not added:
            break
        index += 1
    return selected


def crawl_discovered_college_sites(
    entries,
    *,
    max_sites: int,
    max_pages_per_site: int,
    max_total_pages: int,
    groq_extractor=None,
):
    """Crawl a bounded set of college homepages found in official affiliation directories.

    Only the linked public college website is crawled. Each site receives its own
    host allowlist, robots check, private-network/DNS check, size limit and depth
    limit. This is still academic metadata discovery, not personal-contact scraping.
    """
    selected = _round_robin_institutions(entries)[:max_sites]
    if not selected or max_total_pages < 1:
        return [], {
            "directory_sites_discovered": len(_round_robin_institutions(entries)),
            "college_sites_selected": 0,
            "college_sites_fetched_or_attempted": 0,
            "college_pages_budgeted": 0,
            "college_pages_considered": 0,
            "college_pages_fetched": 0,
            "college_metadata_extracted": 0,
            "college_sites_rejected_by_url_policy": 0,
            "college_by_state": {},
        }

    # Give each selected college at least one page, then allocate remaining
    # capacity evenly; no early state or large directory can consume the budget.
    if max_total_pages < len(selected):
        selected = selected[:max_total_pages]
    allocatable = min(max_total_pages, len(selected) * max_pages_per_site)
    base, remainder = divmod(allocatable, len(selected))

    results = []
    by_state = defaultdict(Counter)
    pages_budgeted = 0
    sites_attempted = 0
    rejected = 0

    for index, (host, entry) in enumerate(selected):
        page_budget = min(max_pages_per_site, base + (1 if index < remainder else 0))
        if page_budget < 1:
            continue
        if not validate_url(entry.college_url, [host], resolve_dns=True):
            rejected += 1
            by_state[entry.state or "unspecified"]["college_site_rejected_by_url_policy"] += 1
            continue

        source = {
            "source_id": f"{_slug(entry.state or 'unspecified')}_{_slug(entry.college_name)}",
            "state": entry.state,
            "institution": entry.college_name,
            "allowed_domains": [host],
            "seed_urls": [entry.college_url],
        }
        crawler = AcademicCrawler(
            source,
            max_pages=page_budget,
            max_depth=1,
            groq_extractor=groq_extractor,
        )
        site_results = crawler.crawl([entry.college_url])
        sites_attempted += 1
        pages_budgeted += page_budget
        results.extend(site_results)
        for item in site_results:
            by_state[entry.state or "unspecified"][item.status] += 1

    status_counts = Counter(item.status for item in results)
    return results, {
        "directory_sites_discovered": len(_round_robin_institutions(entries)),
        "college_sites_selected": len(selected),
        "college_sites_fetched_or_attempted": sites_attempted,
        "college_pages_budgeted": pages_budgeted,
        "college_pages_considered": len(results),
        "college_pages_fetched": (
            status_counts["metadata_extracted"]
            + status_counts["fetched_no_relevant_metadata"]
            + status_counts["metadata_error"]
        ),
        "college_metadata_extracted": status_counts["metadata_extracted"],
        "college_sites_rejected_by_url_policy": rejected,
        "college_by_state": {
            state: dict(counts) for state, counts in sorted(by_state.items())
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Crawl public university and linked college pages for non-personal "
            "academic metadata. Personal contact harvesting is not performed."
        )
    )
    parser.add_argument("--seeds", default="config/source_seeds.csv")
    parser.add_argument("--output-dir", default="output/academic_research")
    parser.add_argument(
        "--max-pages", type=int, default=40,
        help="Maximum URLs visited per university/source before the global budget.",
    )
    parser.add_argument(
        "--max-total-pages", type=int, default=1800,
        help="Global URL-visit budget shared fairly across configured universities.",
    )
    parser.add_argument(
        "--max-college-sites", type=int, default=200,
        help="Maximum official college websites discovered in affiliation directories to crawl (0 disables).",
    )
    parser.add_argument(
        "--max-college-pages", type=int, default=2,
        help="Maximum pages crawled per discovered college website.",
    )
    parser.add_argument(
        "--max-college-total-pages", type=int, default=400,
        help="Separate global page budget for discovered college websites.",
    )
    parser.add_argument("--max-depth", type=int, default=2)
    parser.add_argument("--use-groq", action="store_true")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    seed_path = Path(args.seeds).resolve()
    if not seed_path.exists():
        parser.error(f"Seed file not found: {seed_path}")

    if args.max_pages < 1 or args.max_total_pages < 1:
        parser.error("--max-pages and --max-total-pages must both be positive integers.")
    if args.max_college_sites < 0 or args.max_college_pages < 1 or args.max_college_total_pages < 1:
        parser.error("--max-college-sites must be >= 0; college page budgets must be positive.")

    groq = GroqMetadataExtractor() if args.use_groq else None
    grouped = load_seeds(seed_path)
    results = []
    institution_entries = []
    source_items = list(grouped.items())
    source_count = len(source_items)
    if source_count and args.max_total_pages < source_count:
        parser.error(
            f"--max-total-pages must be at least the {source_count} configured university sources "
            "so every source receives a crawl budget."
        )

    # Allocate the university budget evenly so early states cannot consume it.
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

    # University directories publish official college website links. Crawl only
    # a fair, capped subset of those external sites for academic metadata.
    college_results, college_summary = crawl_discovered_college_sites(
        institution_entries,
        max_sites=args.max_college_sites,
        max_pages_per_site=args.max_college_pages,
        max_total_pages=args.max_college_total_pages,
        groq_extractor=groq,
    )
    results.extend(college_results)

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
        "college_crawl_limits": {
            "max_college_sites": args.max_college_sites,
            "max_college_pages_per_site": args.max_college_pages,
            "max_college_total_pages": args.max_college_total_pages,
        },
        "college_crawl": college_summary,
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
