# Prospect Data Engine

A data-only ingestion and quality pipeline for permitted MBA-prospect datasets. The canonical entry point is `prospect_engine`; it imports authorised exports and submitted lead-form responses, normalises fields, classifies student records only where academic attributes are explicit, deduplicates repeat refreshes, and creates local audit-friendly outputs.

It does **not** scrape LinkedIn profiles, Naukri resumes, private groups or student portals; it does not guess email addresses or make calls/send SMS; and it does not treat vendor status labels or phone-number shape as proof of contact ownership.

## Active components

- **CSV / JSONL import:** provider or institutional exports whose actual licence permits MBA-marketing use and sharing with the named client.
- **Apify dataset import:** retrieves an already-created dataset through the Apify Dataset Items API. It does not launch an Actor. API access does not grant a downstream marketing licence.
- **LinkedIn Lead Sync:** retrieves responses people already submitted through forms owned by the authorised client account. Separate LinkedIn Lead Sync approval, OAuth scope, account role and owner URN are required. It is not a member-profile search endpoint.

## Key source finding

The demo workbook's column patterns resemble outputs from Apify B2B contact-finder actors. This resemblance is a lead for source investigation, not proof of which actor produced the workbook. The currently inspected `code_crafter/leads-finder` actor describes itself as B2B prospecting; `pipelinelabs/lead-scraper-apollo-zoominfo-lusha` explicitly says B2B prospecting only. Do not use these outputs for consumer/student MBA marketing unless the provider gives written permission for that exact purpose and client sharing. See [Demo source review](docs/DEMO_SOURCE_REVIEW.md).

For a direct student-lead source, IndiaStudyChannel describes voluntarily submitted, course-specific higher-education leads, including MBA, and says it exposes APIs to approved educational agencies/institutions. Its published rules limit use to admissions for the institute represented and prohibit onward sharing. The client must qualify as the represented institute or obtain written approval for the actual data flow; this is not a generic resale feed.

## Install (Windows PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
Copy-Item .env.example .env
Copy-Item config/source_registry.example.json config/source_registry.json
```

Edit the local `config/source_registry.json` only after checking the source contract/consent and sharing rights. Keep API tokens in `.env` or a deployment secret manager, never in Git.

## Configure a source

Each source is disabled by default. To enable one, the local registry entry must include all of:

- `enabled: true`
- `is_authorized: true`
- `allowed_purposes` containing `mba_marketing`
- `share_with_client: true` only where the contract/notice permits sharing with the named client
- a permission reference, evidence reference, reviewer and review date

For LinkedIn, map exact `field_question_ids` and `consent_ids` from the client's own form. Do not assume consent. The form must tell people who collects the data, the MBA purpose and which organisation receives it.

For Apify, set `dataset_id` only after the specific Actor, data provenance, downstream use and client-sharing rights have been reviewed. The two B2B actors identified during demo research are not approved student-marketing sources by default.

## Run

```powershell
$env:LINKEDIN_ACCESS_TOKEN = "<client-authorised-token>"
$env:LINKEDIN_VERSION = "202610"
$env:APIFY_API_TOKEN = "<apify-token>"
py -m prospect_engine.cli --registry config/source_registry.json --base-dir . --output-dir output/prospect_engine
```

Only credentials for configured source types are required. Do not copy credentials into the JSON registry.

## Output files

- `master_records.csv`: cumulative exact-deduplicated master.
- `new_records.csv`: unique records added on this run.
- `student_candidates.csv`: rows explicitly carrying degree, college, university and graduation year, and passing the MBA-purpose source and record checks.
- `mba_marketing_candidates.csv`: rows whose source permission, client-sharing right and record-level MBA consent are present; unconsented channel values are blanked.
- `fully_verified_candidates.csv`: subset with consent for both channels and explicit owner-verification flags for both email and mobile.
- `duplicates.csv`: exact email/phone duplicate audit.
- `quarantine.csv`: rows that cannot be treated as usable MBA-marketing prospects.
- `run_report.json`: source-level counts, blocked-source reasons and data-quality totals.

## Quality definitions

- Email syntax and Indian mobile-number shape are formatting checks only.
- Provider values such as `deliverable`, `validated` or `verified` remain in separate provider-status columns. They are never promoted to ownership verification.
- A person is classified as a `student` only if degree, college, university and graduation year are all present explicitly. An intern/entry-level job title does not establish current student status.
- Invalid email and Indian mobile formats are removed from client-facing contact fields and recorded in quality flags.
- Exact email/phone matching is used for dedupe. Similar names are not merged without a reliable identifier.

## Legacy code

`lead_acquisition/` (the BCU/BU-branded registration/outreach app) and `v10_7_engine/` (the older monolithic importer) are retained temporarily for migration/reference but are **not** the canonical pipeline. New functionality belongs in `prospect_engine/`. They can be removed after any existing deployment or data dependency has been confirmed migrated.

## Security and operations

- Never commit contact exports, raw student records, databases, `.env`, provider credentials or permission evidence.
- Make the GitHub repository private before keeping production-derived data in its history; deleting a file from the latest tree does not remove previous commits, forks, caches or clones.
- Rotate any credential that was ever committed to the public repository.
- Do not describe a dataset as student leads unless the education fields support that classification.
