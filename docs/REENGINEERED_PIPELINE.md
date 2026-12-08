# Prospect Engine V11 architecture

## Scope

One maintained code path has two separate jobs:

1. Public academic-source discovery: crawl configured official college/university pages and academic catalogue PDFs for non-personal metadata (institution, degree programmes, academic year, source URL and content hash).
2. Authorised prospect ingestion: process student-submitted or otherwise permitted datasets only after source-level sharing rights and record-level MBA/channel consent are explicit.

The academic crawler does not collect student names, personal contact details, roll numbers or individual result rows. It skips pages and PDFs that look like individual merit/result/candidate lists.

## Modules

- `academic_crawler.py`: robots-aware crawler, domain allowlist, SSRF/private-network block, size/depth limits, HTML/PDF metadata extraction.
- `groq_extractor.py`: optional Groq classification using only page title, headings and deterministic academic tokens; it never receives complete page/PDF text or personal data.
- `crawler_cli.py`: command line for configured public academic sources.
- `engine.py`: fail-closed CSV/JSONL, Apify and LinkedIn Lead Sync import.
- `normalization.py`: normalises permitted email/mobile values and detects generic institutional email mailboxes.
- `identity.py`: exact contact-key resolution, cross-record conflict detection and review-only academic profile matches.
- `apify_dataset.py`: read-only retrieval of an already-created dataset; source terms must independently permit use.
- `linkedin_lead_sync.py`: reads responses already submitted to an authorised client-owned LinkedIn lead form; not a profile search/scraper.

## Identity rules

1. Normalised email and mobile identifiers are exact keys.
2. If email and phone resolve to different master records, quarantine the incoming record.
3. If the identifier matches but the person's name or academic attributes conflict, quarantine for review.
4. If the full academic profile matches but no contact identifier is shared, quarantine for review; never auto-merge by name alone.
5. Exact identifier matches update the existing record's last-seen/source-reference fields; they never create a second master record.
6. Generic role mailboxes (admissions, office, placement, info, etc.) are not accepted as student email addresses.
7. Suppression is persistent across refresh runs. The ledger stores SHA-256 fingerprints, not raw contacts.

## Source permissions

Every enabled source requires:
- explicit `is_authorized: true`;
- `allowed_purposes` including `mba_marketing`;
- `share_with_client: true`;
- permission/evidence references and review metadata.

Each record requires MBA-marketing consent, separate email and phone consent, consent timestamp, consent wording version and a record-level evidence reference. Unconsented channel values are not retained for export. Owner verification is recorded only when a real verification event exists.

## Current academic seeds

The first seed registry covers BCU and Bangalore University official portals, affiliated-college directories and affiliation/programme documents. Merit lists, result pages, convocation lists and third-party examination portals were removed from the seed set. Broader India coverage requires additional verified official-domain seeds.

## Run

```powershell
py -m prospect_engine.crawler_cli --seeds config/source_seeds.csv --output-dir output/academic_research
py -m prospect_engine.cli --registry config/source_registry.json --base-dir . --output-dir output/prospect_engine
```

## Validation

Run `py -m unittest discover -s tests -v`. Tests cover normalisation, duplicate detection, email/phone conflicts, review-only academic matches, role mailbox rejection, suppression, public-source parsing and URL allowlisting.
