# BCU + Bangalore University Undergraduate Source Pipeline — V5

**Run time (UTC):** 2026-10-29T17:03:58.050602+00:00  
**Script:** `bcu_bu_ug_v5_pipeline.py`  
**Output directory:** `output/undergraduate_v5/`

## Scope and processing

This run reparses four official academic PDFs bundled in `output/pdfs/`, using a numeric-preserving OCR/text cleaner. It does not perform a new live web crawl and does not run contact enrichment.

The documents are **2026–27 postgraduate admission merit lists** containing candidates' prior undergraduate qualification details. These rows can support a claim that the listed candidate reported/completed an undergraduate qualification as shown in the source; they are **not** a census of all currently enrolled undergraduate students and do not identify current pre-final/final-year students.

## Reconciled counts

- Raw records extracted from the four PDFs: **279**
- Accepted target-university records: **182**
  - BCU: **79**
  - BU: **103**
- Candidates in the separate Within Karnataka (WK) section: **97**. They are not counted as BCU/BU.
- Other rejected records: **150**
- Unresolved records: **24**
- Sample: **50** rows (25 BCU, 25 BU).
- Distinct normalized target name strings: **177**. This is not a verified count of unique individuals.
- Repeated-name groups requiring identity review: **5**.
- Target records with undergraduate college name: **0**.
- Target records with mobile/email after this run: **0 / 0**. Contact enrichment was not run.

## Important correction

The earlier v4 report counted 200 records as BU because it added all 132 Chemistry records to BU. In the source section, 97 are labelled **Within Karnataka (WK)** and are not explicitly identified as BU or BCU. V5 therefore keeps those 97 in `non_target_karnataka_university_records.csv` and accepts only the 35 Chemistry records in the explicitly BU-labelled section.

The numeric-cleaner fix preserves values such as `11` and `22`. The previous shared text cleaner could collapse doubled numeric digits and corrupt ranks.

## Outputs

- `public_undergraduate_records.csv` — only records labelled BCU or BU.
- `student_sample_50_UG.csv` — up to 50 records, balanced 25/25 and spread across the source lists/rank positions. This is a showcase sample from merit lists, not a random or population-representative sample.
- `non_target_karnataka_university_records.csv` — WK-section candidates kept separate from target counts.
- `affiliation_pending_review.csv` — Non-target Karnataka university records separated for affiliation review.
- `rank_reconciliation.csv` — BCU ranks 1–79.
- `rejected_records.csv` — rejected parser rows with reasons.
- `unresolved_records.csv` — unresolved source rows.
- `identity_collision_audit.csv` — repeated normalized name strings; rows are not automatically merged.
- `row_level_qa_report.csv` — structural checks; a structural pass does not mean all records have received manual source-cell review.
- `college_master.csv` — institutional directory with per-row completeness notes; it does not prove any student's specific undergraduate college.
- `source_inventory.csv` — prior discovered source inventory. HTTP statuses are shown as previously recorded and are not re-fetched by this script.
- `quality_report.csv` — metrics generated from current outputs.

## Contact enrichment

No contact enrichment was performed. Mobile/email columns are blank. The separate `authorized_contact_enrichment.py` can run only against an explicit authorized/opt-in contact CSV, using conservative composite matching and source/permission fields. Format checks do not prove ownership or deliverability.

## Limitations

- The official merit-list sources do not disclose each candidate's undergraduate college in the parsed columns; `undergraduate_college_name` remains blank.
- Repeated names are flagged, not treated as proof of the same person.
- The 97 WK records are outside the current BCU/BU target cohort unless a separate source establishes their individual qualifying university.
- Source inventory entries without status are **not live-verified** in this run.
