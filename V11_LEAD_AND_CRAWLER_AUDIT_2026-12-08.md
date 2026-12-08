# V11 Lead and Academic Crawler Audit — 2026-12-08

## Executive result

The terminal log matches the separate `refactor/prospect-engine-v11-2026-12-08` branch. The reported crash is reproducible from the inspected source: `extract_html_metadata()` calls `node.get("id")` while iterating BeautifulSoup tags, but BeautifulSoup can encounter a Tag whose `attrs` is `None`. That raises the exact `AttributeError` in the user's log and aborts the source crawl before the CLI can write its CSV/report.

The fix branch `fix/v11-crawler-parser-crash` now:
- reads BeautifulSoup attributes defensively, including missing/cleared attribute dictionaries;
- catches page-specific metadata parser errors and records a `metadata_error` result rather than terminating the batch;
- counts parser errors separately in `run_report.json`;
- accepts camelCase/spaced/punctuated column names, maps `position` to the professional job-title field, and combines split first/last name columns;
- includes four regression tests for malformed tags, page-error isolation, camelCase/position mapping, and split names.

These changes are committed on the review branch, not on the V11 base branch.

## Why the current crawl does not produce student contact leads

V11 has two different jobs by design.

### Academic crawler

`prospect_engine.crawler_cli` crawls public university/college pages and PDFs for non-personal academic metadata: institution, programme names, academic years, document type and source evidence. Its code deliberately blocks individual student lists, merit/rank lists, roll/registration identifiers and result pages. It redacts email addresses and phone numbers from text it stores. It is not intended to collect a student's name, personal email or personal mobile.

Therefore, a successful academic crawl can produce a useful official source catalogue and degree/year discovery output, but it should not produce the client's personal contact leads.

### Authorised contact importer

`prospect_engine.engine` is a separate importer. Its configured source must be explicitly enabled, authorized, allowed for `mba_marketing`, approved for sharing with the named client, and carry permission/evidence references plus reviewer and review-date metadata. Each record must independently carry:
- full name and a contact channel;
- MBA marketing consent and separate email and phone consent;
- consent timestamp, wording/version and record-level evidence reference;
- an explicit degree/college/university/graduation-year profile to be classified as a student, or a job-title value to be classified as a professional.

The example `config/source_registry.example.json` has all three source examples disabled, unauthorized, and without allowed purposes or client-sharing approval. If the runtime registry has not been populated with verified source permissions, the importer correctly returns zero records. The actual `config/source_registry.json` is a local/ignored file and was not available for inspection.

The V11 importer accepts CSV, JSONL, authorised LinkedIn Lead Gen responses, and authorised Apify datasets. It does not import Excel workbooks directly. Each workbook sheet would first need to be exported to a separate CSV; conversion does not supply consent or usage rights.

## Regional discovery expansion

The V11 branch now has 100 configured academic-source seed URLs across Karnataka (31), Tamil Nadu (26), Kerala (21), and Andhra Pradesh (22). They cover official state university directories, university roots, undergraduate programme pages and selected affiliated-college directories. Seed counts are URL counts, not numbers of universities or colleges, and the coverage is a regional starting set rather than an exhaustive statewide census.

The crawler now has a balanced global page budget (`--max-total-pages`) and state-level reporting. Where an official affiliation page provides college hyperlinks, it can write an `institution_directory.csv` with institution names, official site URLs and source-page provenance. External college websites are recorded as links and are not automatically crawled in that run. This output contains no personal contacts.

The crawler remains intentionally limited to academic metadata and official institution-directory links. It must not be repurposed to harvest student personal names, private phone numbers or personal email addresses from public lists. Genuine student contacts must enter through a purpose-authorized, consented source.

## Client workbook findings

The uploaded workbook contains five tabs:
- `Placement Officers Email Only`: 481 rows; 73 populated emails; not student data.
- `Placement Officers with Mobile`: 310 rows; 54 populated emails; no populated personal mobile-number field in the mapped column; office/company contacts are not student contacts.
- `Early in Career`: 6,431 rows; 6,392 populated emails; only 5 mobile-number values. It mixes interns and working people. Text scans found 79 headlines mentioning “final year” and 7 mentioning “pre-final”, but these are unverified profile text signals, not academic evidence.
- `Early in Career with Phone`: 730 rows; 730 emails and 730 phone values but only 581 distinct phone values. All rows have `rowType=lead`; seniority is entry for 722 and intern for 8. The tab has no degree, college, university, graduation-year or academic evidence fields.
- `Sheet5`: empty.

The workbook itself does not contain the V11 source-authorization declaration or record-level marketing/email/phone consent fields required by the importer. The phone tab also lacks the fields required to identify a student. Its entries must not be exported as final-year student leads merely because it has names, emails and phone numbers.

The tracked `clean_bachelors_master.csv` is a separate 14.5 MB file. Its schema includes email, sample mobile and passing-year fields; the first rows show missing mobile/passing-year values and notes that email ownership is unverified. The first displayed records are from Bengaluru North University, while the README's stated research scope is BCU and Bangalore University. I inspected the file header and initial rows only, not the whole dataset or a representative aggregate sample, so the complete university mix and usable-contact count remain unverified.

The actual local SQLite database (`data/leads.db`), runtime `config/source_registry.json`, `inputs/exports/` and ignored output files are not tracked in the public branch and were not uploaded in this conversation. Their row-level contents and the exact runtime source configuration could not be audited here.

## Additional qualification gap

V11 currently calls a record a `student` when degree, college, university and graduation year are all present. It calls a record a `professional` when a job title is present but the complete academic profile is absent. That is a useful minimum data classification, but it is not yet a strict proof that a person is currently in the final year of a bachelor's degree. A final-year segment should require explicit degree level (bachelor's), current enrolment/year or semester, expected completion cohort, and source evidence URL/reference. Keep working professionals in a separate segment based on a source-backed current role/seniority field.

## Other run-state checks

- The pasted command uses `--max-pages 40 --max-depth 1`; this is a bounded crawl, not exhaustive coverage of all source pages.
- The seed file is only the configured official-source list. A seed URL is not itself evidence that a page was fetched or that a personal contact exists.
- The 34 tests in the pasted terminal output passed before the live crawl, but the live crawl then failed. Passing unit tests did not cover a Tag with `attrs=None`; two new crawler tests now cover that gap.
- A GitHub Actions workflow has now been added/extended to run the Python test suite for `fix/**` pushes and pull requests targeting `refactor/**`. The first run on the initial parser fix exposed one remaining CSS-selector failure on a Tag with `attrs=None`; the parser was then changed to use safe attribute iteration instead of CSS selectors. A subsequent CI run is in progress for the updated branch. No live crawl was run here.
- The V11 base branch is a different line from the legacy V10/V10.7 main branch. The separate V10.7 fixes were committed to a different audit PR and should not be mistaken for changes in this V11 fix PR.

## Data-handling result

No individual workbook contact rows were exported, enriched, or matched to academic candidates. The workbook was assessed by tab-level counts and field completeness. Formatting or deliverability labels are not proof of identity, contact ownership, consent or client-specific sharing permission.

## Required operational sequence

1. Merge/review the V11 crawler/importer fix into the V11 branch.
2. Run `py -m unittest discover -s tests -v` in the same local V11 checkout.
3. Re-run the bounded academic crawl and confirm that `academic_sources.csv` and `run_report.json` are written even when one source page produces a parser error.
4. Configure a source registry only for sources with documented MBA-marketing and client-sharing rights, then import record-level CSV/JSONL consent evidence.
5. Add explicit final-year bachelor's evidence to the qualification schema before labelling any output as a final-year cohort.

