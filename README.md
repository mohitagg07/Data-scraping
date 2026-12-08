# Prospect Engine V11

A small, auditable Python project for public academic-source discovery and authorised student-prospect imports.

## What this project does

- Crawls configured public university/college pages and PDFs for **non-personal academic metadata**.
- Obeys \`robots.txt\`, stays inside configured host allowlists, blocks private-network URLs and limits request size/depth.
- Skips pages that look like individual student result, merit, rank, roll-number or candidate lists.
- Skips static assets and archive/font files rather than treating them as academic pages.
- Counts a page as \`metadata_extracted\` only when a degree programme or academic-year token is actually found; generic university landing pages are recorded separately.
- Records fetched pages with no relevant metadata and unavailable pages separately, with source URLs and reasons.
- Extracts institution, degree-programme and academic-year metadata with deterministic Python rules.
- Optionally asks Groq to classify already-extracted page headings. It never sends full page/PDF text, student names or contact details to Groq.
- Imports CSV/JSONL, approved Apify dataset exports and authorised LinkedIn Lead Gen form responses only when source permissions and record-level consents are explicit.
- Normalises permitted contacts, rejects generic institutional email mailboxes, detects exact email/phone duplicates, flags cross-record conflicts and keeps a hash-only suppression ledger.
- Refreshes matching records in place and keeps source provenance.

## Important limits

The academic crawler is **not a personal-contact scraper**. It does not extract student names, personal email addresses, mobile numbers, roll numbers or individual result records from public pages/PDFs. It also does not scrape LinkedIn profiles, Naukri/Resdex resumes, private groups or student portals.

The academic crawler's seed set includes official BCU and Bangalore University undergraduate syllabus/course pages and other public university pages. It excludes global navigation when extracting page evidence, identifies postgraduate calendars separately, and does not interpret AQAR/IQAC reporting periods as graduate years. Add further official domains only after checking their terms and robots policy.

The contact importer accepts only datasets whose documented rights permit MBA marketing and transfer to the named client, plus record-level consent for the relevant contact channels. A syntactically valid email or mobile number is not ownership verification.

## Install (Windows PowerShell)

\`\`\`powershell
py -3.11 -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
py -m pip install -r requirements.txt
Copy-Item .env.example .env
Copy-Item config/source_registry.example.json config/source_registry.json
\`\`\`

Keep real API keys and data in local \`.env\`, \`config/source_registry.json\`, \`inputs/exports/\` and \`output/\`. These are ignored by Git.

## Run public academic metadata discovery

Deterministic extraction works without Groq:

\`\`\`powershell
py -m prospect_engine.crawler_cli --seeds config/source_seeds.csv --output-dir output/academic_research --max-pages 80 --max-depth 2
\`\`\`

The report distinguishes URLs considered, pages fetched, pages with extracted metadata, fetched pages without relevant metadata, skipped/unavailable URLs and ignored static assets. A generic university homepage is not counted as an academic metadata extraction.

Optional Groq classification:

\`\`\`powershell
$env:GROQ_API_KEY = "your-key"
$env:GROQ_MODEL = "openai/gpt-oss-20b"
py -m prospect_engine.crawler_cli --use-groq
\`\`\`

Groq is optional. Use a model available to your account; free-tier availability and quotas are controlled by Groq and may change. When the API is absent, rate-limited or fails, deterministic extraction continues.

## Run an authorised contact-data import

1. Copy \`config/source_registry.example.json\` to \`config/source_registry.json\`.
2. Configure a source only after verifying its licence/consent and client-sharing rights.
3. Put the authorised CSV under \`inputs/exports/\` and map its path in the registry.
4. Ensure each row contains MBA-marketing consent, separate email/phone channel consent, consent timestamp, wording version and a consent-evidence reference.
5. Run:

\`\`\`powershell
py -m prospect_engine.cli --registry config/source_registry.json --base-dir . --output-dir output/prospect_engine
\`\`\`

The engine will fail closed when source permission is incomplete. It will not guess missing consent or generate email/phone details.

## Duplicate and conflict rules

- Exact normalised email or Indian mobile match: update the existing master record; do not create a second lead.
- Email and phone matching different existing records: quarantine as an identity conflict.
- Same academic profile but no shared contact identifier: quarantine for review; do not auto-merge based on name alone.
- Generic mailboxes such as \`admissions@\`, \`info@\`, \`placement@\` and \`office@\`: reject as student email addresses.
- A contact present in the suppression ledger: quarantine it on every later refresh.
- Suppression stores only a SHA-256 fingerprint, not the raw email or phone.

Add a suppression entry (the raw value is not written to the ledger):

\`\`\`powershell
py -m prospect_engine.cli --suppress-email "person@example.org" --suppression-reason "opt_out"
py -m prospect_engine.cli --suppress-phone "9876543210" --suppression-reason "opt_out"
\`\`\`

## Outputs

Academic crawler:
- \`academic_sources.csv\`: source URL, institution hint, document type, degree programmes, academic years, fetch timestamp, content hash, status and a status explanation.
- \`run_report.json\`: separate counts for URLs considered, successfully fetched pages, meaningful metadata extractions, pages fetched without relevant metadata, unavailable URLs and skipped static assets. The crawler records zero individual names/contact details.

Authorised contact importer:
- \`master_records.csv\`: cumulative unique master.
- \`new_records.csv\`: only new unique people.
- \`updated_records.csv\`: existing people refreshed from another authorised source.
- \`student_candidates.csv\`: explicit academic profiles.
- \`mba_marketing_candidates.csv\`: eligible records with documented MBA consent and authorised sharing.
- \`complete_contact_candidates.csv\`: eligible records containing both email and mobile.
- \`fully_verified_candidates.csv\`: subset with genuine owner-verification flags for both channels.
- \`duplicates.csv\`, \`identity_conflicts.csv\`, \`quarantine.csv\`, \`suppression.csv\`, \`run_report.json\`.

All outputs are local and Git-ignored.

## Tests

\`\`\`powershell
py -m unittest discover -s tests -v
\`\`\`

## Repository structure

\`\`\`
prospect_engine/
  academic_crawler.py
  crawler_cli.py
  engine.py
  identity.py
  normalization.py
  groq_extractor.py
  apify_dataset.py
  linkedin_lead_sync.py
config/
  source_seeds.csv
  source_registry.example.json
inputs/
  authorized_contacts_template.csv
tests/
\`\`\`

Legacy BCU/BU registration, outreach, versioned V10 pipelines and one-off scratch scripts have been retired from this branch. Their history remains in Git; removing them from the current tree does not rewrite previous commits.
