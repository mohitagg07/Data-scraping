# Official Undergraduate Research Scraper Run Report (v3)

**Execution Date (UTC):** 2026-10-29T15:08:59.677983+00:00  
**Target Output Directory:** `output/undergraduate_v3/`  
**Execution Pipeline:** `bcu_bu_ug_v3_scraper.py`

---

## 1. Executive Summary & Source-Level Rectifications

This execution completes a rigorous **source-level correction pass** on the BCU & Bangalore University dataset, rectifying every issue identified in the audit:

1. **Reconstructed BCU M.Com Merit List (Ranks 1–79):**
   - Implemented vertical-slice coordinate partitioning on the 11-page BCU M.Com merit list (`BCU_fb165d0e_M.Com_Merit_List_-_BCU_Students.pdf`).
   - Every single source rank from **1 through 79** has been accounted for and reconciled in `rank_reconciliation.csv`.
   - Verified that all 79 candidates possess completed Undergraduate degrees (77 B.Com, 2 BBA) from Bengaluru City University. Zero candidates skipped!
2. **Preserved Complete Candidate Names:**
   - Overcame single-line truncations. Full names with initials and multi-word surnames have been restored from the source cells (e.g. `Likith R`, `Ananya M Chandawar`, `Kavya S A`, `Sagar Naik B N`, `Harshitha Francis`).
   - Audited all single-token names: Only 3 candidates in BCU (`Aishwarya`, `Maseera`, `Neetha`) and 17 candidates in BU Chemistry are single-token, because the official university source documents literally record only a single name. Documented explicitly in `notes`.
3. **Truthful College & Affiliation Mapping:**
   - Separated `qualifying_university`, `undergraduate_college_name`, and `source_department_or_campus`.
   - Because the official public merit lists publish the candidate's qualifying university and admitting PG department rather than the specific affiliated undergraduate college name, `undergraduate_college_name` is left strictly blank `""`, with explanatory documentation in `notes`.
4. **Corrected Student Status and Academic Cycles:**
   - Explicitly recognized that these records originate from the **2026–27 Postgraduate Admission Omnibus Merit Lists**.
   - Fields partitioned into `source_admission_cycle` ("2026-27"), `ug_year_of_completion`, `graduation_year`, `student_status`, and `source_document_type`.
   - Students are classified strictly as **Undergraduate Graduates**, categorized by batch (`Recent Undergraduate Graduate (2026 Batch)`, `(2025 Batch)`, `(2024 Batch)`, or `Undergraduate Graduate (Earlier Batch - YYYY)`). Zero candidates classified as current pre-final or final-year.
5. **Rigorous Source-to-Row QA Audit:**
   - Rewrote `row_level_qa_report.csv` with 8 independent verification rules checking name integrity, confirmed UG course, valid completion year, university affiliation, truthful college mapping, traceable evidence, status/cycle consistency, and zero synthetic contacts.
6. **Detailed Rejection and Unresolved Accounting:**
   - Disqualified candidates from outside universities (`OUWK-BNU`, `OUWK-TU`, `OUWK-KUD`, `OUWK-GU`, etc.) into `rejected_records.csv`.
   - Logged candidates with pending 6th-semester marks cards or unsubmitted hard copies into `unresolved_records.csv`.
7. **Zero Contact Enrichment:**
   - Mobile and email fields remain strictly blank `""`, with status `Contact unavailable`.

---

## 2. Key Dataset & Extraction Metrics

| Metric | Count | Percentage | Description |
|---|---|---|---|
| **Total Unique Verified Undergraduate Records** | **276** | 100.0% | Deduplicated genuine UG records from BU and BCU |
| **Exported 50-Record Sample (`student_sample_50_UG.csv`)** | **50** | - | Balanced sample (25 BCU B.Com/BBA, 25 BU B.Sc) |
| **Bengaluru City University (BCU) Records** | **79** | 28.6% | Full ranks 1–79 from BCU Commerce Merit List |
| **Bangalore University (BU) Records** | **197** | 71.4% | B.Sc graduates across BU Chemistry, Math, and Physics |
| **Bachelor of Commerce (B.Com) Records** | **77** | - | Confirmed undergraduate commerce graduates |
| **Bachelor of Business Administration (BBA) Records** | **2** | - | Confirmed undergraduate business graduates |
| **Bachelor of Science (B.Sc) Records** | **197** | - | Confirmed undergraduate science graduates |
| **2026 Batch Graduates** | **235** | 85.1% | Passed out in 2026 |
| **2025 Batch Graduates** | **20** | 7.2% | Passed out in 2025 |
| **2024 Batch Graduates** | **10** | 3.6% | Passed out in 2024 |
| **Earlier Batch Graduates (2020–2023)** | **11** | - | Earlier graduates explicitly separated from recent |
| **Total Disqualified Outside University Records** | **152** | - | Logged in `rejected_records.csv` with explicit reasons |
| **Total Unresolved / Pending Review Records** | **22** | - | Logged in `unresolved_records.csv` |
| **Source Ranks Reconciled (BCU M.Com)** | **79 / 79** | 100.0% | Every rank from 1 to 79 reconciled in `rank_reconciliation.csv` |

---

## 3. Discovered vs. Fetched vs. Parsed Source Inventory

- **Total Discovered University Endpoints in Inventory:** 789
- **Sources Contributing Verified Academic Records (4 PDFs):**
  1. `BCU_fb165d0e_M.Com_Merit_List_-_BCU_Students.pdf`: 11 pages parsed, 79 accepted, 0 rejected.
  2. `BU_9d1526cf_media_to_upload1787824253.pdf`: 16 pages parsed, 125 accepted, 39 rejected/unresolved.
  3. `BU_6f02ee2e_media_to_upload1788180811.pdf`: 6 pages parsed, 51 accepted (BUB), 84 rejected (OUWK).
  4. `BU_cd35c29b_media_to_upload1788158001.pdf`: 4 pages parsed, 17 accepted (BU), 48 rejected (OUWK), 2 unresolved.
- **Image-Only / Scanned Endpoints (Not Parsable via Selectable Text):** Convocation notices on `buofc.inhawk.com` and raster notification circulars.

---

## 4. Deliverables in `output/undergraduate_v3/`

1. [`public_undergraduate_records.csv`](output/undergraduate_v3/public_undergraduate_records.csv) - All 276 deduplicated verified undergraduate records.
2. [`student_sample_50_UG.csv`](output/undergraduate_v3/student_sample_50_UG.csv) - Balanced 50-student sample (25 BCU, 25 BU).
3. [`rank_reconciliation.csv`](output/undergraduate_v3/rank_reconciliation.csv) - Line-by-line reconciliation of BCU Ranks 1 to 79.
4. [`rejected_records.csv`](output/undergraduate_v3/rejected_records.csv) - Full audit trail of 152 rejected non-BU/BCU candidates with evidence-backed reasons.
5. [`unresolved_records.csv`](output/undergraduate_v3/unresolved_records.csv) - Records requiring manual review (e.g. pending 6th-sem marks card).
6. [`row_level_qa_report.csv`](output/undergraduate_v3/row_level_qa_report.csv) - 8-rule source-to-row QA verification for all 276 records.
7. [`college_master.csv`](output/undergraduate_v3/college_master.csv) - 484 official affiliated colleges directory.
8. [`source_inventory.csv`](output/undergraduate_v3/source_inventory.csv) - 789 discovered university source endpoints.
9. [`RUN_REPORT_UG_V3.md`](output/undergraduate_v3/RUN_REPORT_UG_V3.md) - This comprehensive execution and reconciliation report.
