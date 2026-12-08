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

The academic crawler's seed registry currently contains 118 official university/state-directory URLs across four southern states: Karnataka (34), Tamil Nadu (28), Kerala (23), and Andhra Pradesh (33). The 118 seed URLs include official university portals, state directories, undergraduate syllabus/course pages, and selected affiliated/constituent-college directories. The crawl then discovers official college-site links from those directory pages and can visit a capped, state-balanced sample of them. These are seed URLs, not a claim that every institution in each state has been exhaustively indexed. The registry includes state university directories, university homepages, undergraduate syllabus/course pages, and selected affiliated-college directory pages. It follows only configured institution domains, respects `robots.txt`, and applies a fair global page budget so early sources cannot consume the entire crawl. It excludes global navigation when extracting page evidence, identifies postgraduate calendars separately, and does not interpret AQAR/IQAC reporting periods as graduate years. Add further official sources only after checking their terms and robots policy.

The regional seed list is informed by official sources including the [Government of Karnataka university links directory](https://padakanaja.karnataka.gov.in/major_links), [Tamil Nadu Lok Bhavan state-university list](https://lokbhavan.tn.gov.in/univerisites-in-tamil-nadu/), [Kerala Higher Education Department university directory](https://highereducation.kerala.gov.in/index.php/universities), [University of Kerala affiliated-college directory](https://www.keralauniversity.ac.in/affiliated-colleges), [University of Calicut affiliated-college list](https://www.cuonline.uoc.ac.in/college-list), and [Andhra Pradesh Department of Technical Education](https://dteapengg.in/).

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
py -m prospect_engine.crawler_cli --seeds config/source_seeds.csv --output-dir output/academic_research --max-pages 40 --max-total-pages 1800 --max-college-sites 200 --max-college-pages 2 --max-college-total-pages 400 --max-depth 2
\`\`\`

The report distinguishes URLs considered, pages fetched, pages with extracted metadata, fetched pages without relevant metadata, parser errors, skipped/unavailable URLs and ignored static assets, broken down by state and university. The crawler writes `institution_directory.csv` with college names and official website links found on affiliated-college directory pages. Directory discovery now removes navigation/sidebar/footer content before evaluating a page, ignores generic navigation labels and non-institution links, resolves generic card actions such as “Know More” from the college heading, and deduplicates canonical site URLs while preserving multiple constituent-college paths hosted on one university domain. By default, it then crawls up to 200 of those official college sites, fairly interleaved across states, with up to 2 pages per site and a separate 400-page budget. Each college site has its own host allowlist, DNS/private-network checks, robots policy, request limits and depth cap. Set `--max-college-sites 0` to disable this second pass, or adjust the three `--max-college-*` budgets. This second pass extracts academic metadata only; it does not collect personal names, emails or phone numbers. The `--max-total-pages 1800` budget is shared evenly across university sources; the college-site page budget is separate.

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

### Client-ready contact rules

- A syntactically valid 10-digit Indian mobile is not considered a verified personal number.
- Personal mobile numbers are client-ready only when the row includes phone consent and an explicit owner-verification result.
- A final-year bachelor's student requires explicit bachelor/undergraduate level, current enrolment, a final-year marker and an academic evidence reference. Passing year alone is not enough.
- A working-professional lead requires a current job title, employer and employment status, plus the same consent/owner-verification checks.
- Office, switchboard, placement, admissions, reception and other institution-role contacts are excluded from person-level exports.
- Shared phone/email identifiers that point to different people are quarantined, not guessed or attached by name.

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
- `academic_sources.csv`: source state, university, source URL, document type, degree programmes, academic years, fetch timestamp, content hash, status and a status explanation.
- `institution_directory.csv`: college/institution name, official website URL and the official university directory page that published the link. No private contact details are included.
- `run_report.json`: counts for URLs considered, successful fetches, meaningful metadata extractions, parser errors, unavailable URLs, skipped static assets, per-state results and institution links discovered. The academic crawler records zero individual student names, personal contacts or student identifiers.

Authorised contact importer:
- \`master_records.csv\`: cumulative unique master.
- \`new_records.csv\`: only new unique people.
- \`updated_records.csv\`: existing people refreshed from another authorised source.
- \`student_candidates.csv\`: explicit academic profiles.
- \`mba_marketing_candidates.csv\`: eligible records with documented MBA consent and authorised sharing.
- \`complete_contact_candidates.csv\`: eligible records containing both email and mobile.
- \`fully_verified_candidates.csv\`: subset with genuine owner-verification flags for both channels.
- \`client_ready_leads.csv\`: only records with explicit source permissions, separate email/phone consent and owner verification for both personal channels; students and professionals are separately labeled.
- \`client_ready_student_leads.csv\`: only currently enrolled bachelor's students with an explicit final-year marker and academic evidence reference, plus verified email/mobile ownership.
- \`client_ready_professional_leads.csv\`: only working professionals with a supplied role, employer and employment status, plus verified email/mobile ownership.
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
