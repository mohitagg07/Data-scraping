# Lead Pipeline Audit — 2026-12-08

## Executive finding

The uploaded Varun Bhat workbook is not a clean, verified final-year undergraduate contact list. It contains mixed populations: placement officers, current/early-career employees, interns, and some student profile descriptions. Sheet labels alone do not establish student status.

## Workbook inventory

| Sheet | Rows | Contact data | Limitation |
|---|---:|---|---|
| Placement Officers Email Only | 481 | 73 populated emails; no populated mobile values | Placement/career-office contacts, not target students |
| Placement Officers with Mobile | 310 | 54 populated emails; no populated personal mobile_number values | Placement-office contacts and organization/company information |
| Early in Career | 6,431 | 6,392 emails; only 5 mobile_number values | Mixed early-career employee/intern dataset; some headlines describe students |
| Early in Career with Phone | 730 | 730 emails and 730 phone values; no education/headline fields; rowType=lead for all rows | Not demonstrably a student list. seniority=entry for 722 and intern for 8; titles are professional roles |
| Sheet5 | 0 | None | Empty |

In the broad Early in Career sheet, 79 profile headlines contain “final year” and 7 contain “pre-final”. These are screening signals only, not independently verified current academic status. That sheet has effectively no personal mobile coverage for those entries.

In the phone-enabled sheet, 149 phone values are duplicates (581 unique phone values among 730 rows). Some numbers are formatted with 10, 11, 12, 13 or 14 digits. EmailStatus=deliverable does not prove student identity, phone ownership, consent, or permission for this client’s stated purpose.

## Repository findings

1. The V10.4 audit reports 546 source academic records and 540 deduplicated candidates, but zero genuine verified personal emails and zero genuine verified mobile numbers. It evaluated two contact entities and rejected both (an institutional switchboard and a reserved-domain test fixture).
2. V10.4 unique_student_candidates.csv marks candidates as not having an authorized contact.
3. The V5 package audit explicitly says contact enrichment was not run and target records had no email/mobile data.
4. The V10 pipeline reads active contacts only from inputs/authorized_contacts.csv. The fixture file is not the active source. That fail-closed behaviour should not be bypassed by importing the workbook as if the spreadsheet itself proved authorization.
5. The supplied terminal output shows 34 unit tests passing, but its live crawler crashes in BeautifulSoup because an element’s attrs is None while the extractor calls .get('id'). The process exits before writing run_report.json or academic_sources.csv. Unit tests passing did not validate this live crawl.
6. The command python -m prospect_engine.crawler_cli is not consistent with the current public main tree inspected: prospect_engine/academic_crawler.py and prospect_engine/crawler_cli.py are absent. The pasted log comes from a different or unpushed local working tree, or another branch. The repository’s documented V10 runner is run_v10_pipeline.bat / python bcu_bu_v10_pipeline.py and consumes local PDF assets plus authorized contact input; it is not that crawler command.

## Why no usable leads are coming out

- Academic extraction and contact acquisition are separate pipelines. Public merit/convocation documents may support academic-list presence but do not provide universal personal phone/email records.
- The V10 pipeline is a deterministic extraction and audit pipeline, not a web-scale student contact discovery engine. Its source inventory and query generator describe sources/queries; the runner itself processes local PDFs and V6 CSVs.
- Contact matching deliberately requires a separate authorized contact file. With no eligible authorized source, zero contact-enriched leads is the expected result.
- The client workbook’s phone-enabled sheet supplies contact fields, but it does not establish student status, source provenance, consent, allowed use or authority to repurpose the dataset.

## Additional V10.7 and repository-wide findings

The current V10.7 path has several separate defects beyond the local BeautifulSoup crash:

1. **Multi-sheet ingestion:** the original Excel importer loaded only the first worksheet. The branch now reads every worksheet, tracks the sheet name in provenance, and keeps unlisted sheets unauthorized.
2. **Filename-based authorization:** the original bulk importer inferred permission references from words such as `tpo`, `placement`, and `authorized_contacts`, and accepted a non-empty row permission string as authorization. The branch removes this inference. CSV/XLSX input now needs an explicit source manifest containing a permission reference, the configured purpose, student-consent confirmation, contact-verification confirmation, and (for workbooks) an explicit allowlist of worksheets. A manifest is an operator attestation and still needs to be backed by the actual agreement/consent evidence.
3. **Direct-registration gate:** the original bulk runner treated the mere presence of `data/leads.db` as authorization and did not consistently apply the separate opt-in engine. The branch now requires both channel consents, both completed verification statuses, the configured consent purpose/version/timestamp, and successful real-provider dispatch evidence from the verification audit.
4. **Duplicate poisoning:** previously, an unauthorized row could reserve an email/mobile key before it was quarantined. The branch now quarantines before deduplication, so an unauthorized contact cannot block a later approved record.
5. **Suppression:** the bulk importer previously ignored the `opt_outs` registry. The branch now checks that registry for new imports and removes suppressed contacts from previously retained client exports.
6. **Generated institutional emails:** the college partnership engine generated government email patterns and heuristic private-college name-slug emails while writing them into institutional contact columns. The branch now leaves these email fields blank for those unverified cases and preserves explanatory evidence instead.
7. **Academic qualification gap:** the V10.7 client export schema is only `name,email,mobile_number,college_name,passing_year`. It does not require an explicit degree level, current enrolment/final-year status, or an academic evidence URL/page. Therefore a row with a passing year is not, by itself, proof that the person is currently in the final year of a bachelor's degree. This remains an outstanding design requirement before labeling exports “final-year student leads”.
8. **Outdated and conflicting run instructions:** `VERSION.txt` identifies V6 as primary; `run_pipeline.bat` starts V5; `run_v10_pipeline.bat` starts V10; and the separate V10.7 runner expects `output/college_master.csv`. That file is not tracked in the current GitHub tree (the `output/` directory is ignored), and the V10.7 college engine raises `FileNotFoundError` if the required college master was not generated first. README instructions still describe older test counts and workflows. There is no GitHub Actions workflow in the repository to execute regression tests on this branch.
9. **Large master CSV:** `clean_bachelors_master.csv` is a 14.5 MB tracked file. Its header includes `original_email`, `normalized_email`, `sample_mobile_number`, `mobile_match_status`, and `passing_year`. The first rows include records with `NO_MOBILE_IN_MASTER`, blank passing year, and email notes stating ownership is unverified. Only its schema and initial rows were inspected here; a row-by-row or aggregate audit of the complete 14.5 MB file has not been completed. Do not interpret its “unique” email classification as verified ownership or permission.

### Changes made on the audit branch

- Corrected V10's static source-access labels and hard-coded document count.
- Added reporting regression tests.
- Reworked V10.7 workbook ingestion, source authorization and direct opt-in qualification.
- Added opt-out/suppression checks and moved authorization checks ahead of deduplication.
- Removed generated/unverified institutional email addresses from college prospects.
- Added regression tests for these cases.

These changes are in the review branch and pull request, not in `main`. They have not been executed against the full local working copy because the crawler code in the user's traceback is not in the repository's public main branch and the local environment here cannot clone the repository to run its test suite.

## Required repair for the local crawler crash

The immediate defect shown in the traceback is a direct attribute access:

```python
str(node.get("id") or "")
```

BeautifulSoup tags may have attrs=None (for example, malformed or cleared nodes). Add a defensive helper:

```python
def _safe_attr(node, key, default=""):
    attrs = getattr(node, "attrs", None)
    if not isinstance(attrs, dict):
        return default
    value = attrs.get(key, default)
    return default if value is None else value
```

Replace direct node.get(...) accesses in the extractor with the helper and add a regression test using a tag with cleared/absent attributes. Also isolate exceptions per URL so one malformed page cannot abort the complete source run; always write a run report with failed-page diagnostics.

The exact crawler files in the traceback are absent from GitHub main, so this patch must be applied to the actual local crawler branch once it is synced/published. Modifying a similarly named but unrelated file would be unsafe.

## Client-ready lead contract

Keep academic evidence and contact evidence separate. A client-ready record should require:
- Full name, university/college, programme, graduating cohort, and exact academic evidence URL/page.
- Email/mobile from a source authorized for the exact disclosed purpose.
- Provider/source ID, permission document/reference, allowed purpose, consent status and timestamp.
- Separate indicators for syntax validity, deliverability, number-format validity and verified ownership.
- Deterministic identity matching with conflict quarantine; never attach contacts on name alone.
- Duplicate, suppression and opt-out checks before export.

Do not label a record verified or client-ready unless all required evidence and permission gates pass.

## Recommended next steps

1. Reconcile the local crawler package with GitHub by publishing the actual prospect_engine files or identifying the correct repository/branch.
2. Apply the malformed-Tag fix and regression test against the real traceback path.
3. Re-run a bounded live crawl and require run_report.json even when individual pages fail.
4. Run an aggregate-only workbook audit; keep the uploaded workbook unchanged. Do not attach the 730 phone-enabled entries to academic candidates unless written source provenance and purpose-specific authorization are supplied.
5. Confirm the client’s actual intended use (education/course marketing, recruitment, scholarships, or another purpose) and obtain the permission/consent evidence governing the supplied list.

## Scope and limitations

The public GitHub main branch, uploaded workbook, and pasted terminal output were inspected. The local prospect_engine files in the traceback were not present in the current GitHub main tree. No live source crawl was run here. No contact rows were exported or newly enriched.