# Final Package Audit (V5)

Build date: 2026-10-29

## Base ZIP inspected
`BCU_BU_Research_Scraper(1).zip`

## Changes applied
- Added `bcu_bu_ug_v5_pipeline.py` as the preferred local pipeline.
- Fixed numeric OCR handling: true ranks such as 11 and 22 are preserved. If an entire row clearly has pairwise duplicated OCR tokens, the row is normalized as a row-level OCR artifact.
- Reparsed the bundled academic PDFs and regenerated `output/undergraduate_v5/`.
- Counted only explicit BCU/BU list sections as target records.
- Moved the separate Chemistry `Within Karnataka (WK)` section into `non_target_karnataka_university_records.csv` rather than counting it as BU.
- Updated the BCU PDF and listing URLs to the current official URLs recorded in the source inventory.
- Added source-list/rank-aware QA, repeated-name collision flags, quality metrics, and report language that does not claim person-level uniqueness or complete manual verification.
- Updated the contact enrichment utility to accept the V5 field names and require source/permission metadata plus unique composite matching.
- Updated the authorized contact template and run scripts.
- Tightened contact enrichment: explicit restricted-use phrases block matching even when a positive keyword is also present.
- Rewrote target records' `extraction_quality_status` to `SOURCE_BACKED_STRUCTURAL_CHECKS_PASS_MANUAL_REVIEW_REQUIRED`; legacy `PASSED_VERIFIED_UNDERGRADUATE` labels are not retained in V5.
- Removed old root-level sample exports that contained generated/synthetic mobile/email values.
- Added warnings to historical V2/V3/V4 output folders. Current exports are under `output/undergraduate_v5/`.

## V5 run results from bundled PDFs
- Raw records parsed: 279
- BCU target records: 79
- BU target records: 103
- Separate WK-section records: 97
- Other rejected records: 150
- Unresolved records: 24
- Sample: 50 rows (25 BCU, 25 BU), 50 distinct normalized name strings
- Contact enrichment run: no
- Target records with mobile/email in V5 output: 0 / 0
- Source rank key collisions within accepted target records: 0
- Mathematics source ranks: 1–51 without numeric-doubling corruption
- Source inventory: 789 rows; 44 rows have HTTP statuses recorded in the saved prior inventory, 745 do not

## Validation
- `python bcu_bu_ug_v5_pipeline.py --pdf-dir output/pdfs --out-dir output/undergraduate_v5` completed successfully.
- Unit test suite: 45 tests passed (including authorized-contact gate regression tests).
- Includes test fixtures for authorized contact enrichment; fixture contacts are isolated to temporary test files and were not written into production outputs.

## Data caveats
- The source PDFs are 2026–27 postgraduate admission merit lists containing previous undergraduate qualification fields, not a comprehensive census of current undergraduate students.
- Specific undergraduate college names are blank because the source tables do not establish those fields.
- The five repeated normalized-name groups are flagged for identity review; names alone do not prove that records are the same individual.
- The V5 script reparses local bundled PDFs; it does not perform a fresh crawl of all 789 discovered endpoints.

## Final package QC addendum

- Latest V5 regeneration succeeded after the final status-label and enrichment-gate changes.
- Current V5 target pool: 182 records (79 BCU, 103 BU); 97 WK records kept separately.
- V5 sample: 50 rows (25 BCU, 25 BU), with 50 distinct normalized name strings.
- Target records' `extraction_quality_status` consistently says manual source review is still required.
- Contact fields are blank throughout outputs; enrichment is not run by the default pipeline.
- Final regression suite: 45 tests passed.
