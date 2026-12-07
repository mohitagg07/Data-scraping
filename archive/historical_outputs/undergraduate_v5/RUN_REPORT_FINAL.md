# BCU + Bangalore University Final Research Scraper Run Report

**Execution Timestamp (UTC):** 2026-10-29T17:03:58.051604+00:00  
**Pipeline Entry Point:** `bcu_bu_ug_v5_pipeline.py`  
**Execution Command:** `python bcu_bu_ug_v5_pipeline.py --pdf-dir output/pdfs --out-dir output/undergraduate_v5`  
**Output Directory:** `output/undergraduate_v5/`  
**Package Version:** Version 3.0 (V5 Consolidated Final)

---

## 1. Executive Summary & Objective

The primary objective of this project is to execute the existing academic extraction pipeline, verify all results with mathematical precision, and deliver an auditable, source-backed academic dataset from official university documents without fabricating student information or contact details.

### Source Coverage & Scope Limitations:
- **Bengaluru City University (BCU):** Confirmed candidate records from the official BCU M.Com merit list (ranks 1–79).
- **Bangalore University (BU):** Confirmed candidate records from the official Bangalore University Postgraduate Provisional Omnibus Merit Lists across three science disciplines: Chemistry (BUB section), Mathematics (BUB section), and Physics (BUB section).
- **Within Karnataka (WK) Records:** 97 candidate records appearing under the "Within Karnataka (WK)" section in the BU Chemistry merit list. These records are explicitly segregated into `affiliation_pending_review.csv` / `non_target_karnataka_university_records.csv` and are **not** counted as BU or BCU records.
- **Academic Context:** The records originate from official **2026–27 postgraduate admission omnibus merit lists** that publish candidates' previous undergraduate qualifications (e.g. B.Com, BBA, B.Sc) and year of completion. These records confirm prior undergraduate degree completion; they are **not** a comprehensive census of currently enrolled undergraduate students and do not identify current pre-final or final-year students.
- **College Name Policy:** `undergraduate_college_name` is strictly left blank (`""`) across all records because the source merit lists establish candidate qualifying university and admitting department/campus, but do not publish individual undergraduate colleges.
- **Zero-Contact Policy (Phase 5):** Contact enrichment was **strictly disabled**. All phone numbers (`mobile_number`), emails (`email_id`), and contact sources (`contact_source_url`) are completely blank. Zero synthetic phone numbers, guessed emails, or fabricated sources exist.

---

## 2. Reconciled Pipeline Counts

All figures are dynamically computed from the generated CSV outputs:

| Category | Count | Status / Destination File |
|---|---|---|
| **Total Source Records Reparsed** | **279** | Combined raw rows from the 4 official academic PDFs |
| **Accepted Target University Records** | **182** | `public_undergraduate_records.csv` |
| ├─ Confirmed BCU Records | 79 | M.Com Omnibus Merit List (Ranks 1–79 reconciled) |
| └─ Confirmed BU Records | 103 | Chemistry BUB (35), Mathematics BUB (51), Physics BUB (17) |
| **Separate Within Karnataka (WK) Records** | **97** | `affiliation_pending_review.csv` (non-target state universities) |
| **Rejected Outside Records** | **150** | `rejected_records.csv` (OUWK, Outside Karnataka, non-target univs) |
| **Unresolved Records Requiring Review** | **24** | `unresolved_records.csv` (22 Chem pending hard copy/marks, 2 Phys pending marks cards) |
| **Showcase Student Sample** | **50** | `student_sample_50_UG.csv` (balanced 25 BCU / 25 BU, spread across ranks) |

---

## 3. Data Integrity & Verification Analysis

### A. Graduation Year Evidence:
- **Target Records with Supported Graduation-Year Evidence:** **182 / 182 (100.0%)**
- **WK Records with Supported Graduation-Year Evidence:** **97 / 97 (100.0%)**
- Every accepted record contains explicit passing year evidence (e.g. `Passing Year: 2026`) cross-referenced against `academic_evidence`.

### B. Name & Text Preservation:
- **Complete Names Preserved:** **182 / 182 (100.0%)**
- Vertical coordinate slicing and safe text normalization preserve full initials and multi-token surnames without truncation (e.g. `Likith R`, `Niveditha L`, `Ananya M Chandawar`).
- **Numeric Preservation:** Dedicated `safe_doubled_text` function prevents OCR cleaning functions from corrupting numeric ranks such as `11` and `22`. Ranks 11 (`Supreeth K`) and 22 (`Yashu B`) in Mathematics and ranks 11 (`Niveditha L`) and 22 (`Shreya S`) in BCU are verified uncorrupted.

### C. College & Contact Verification:
- **Known Undergraduate Colleges:** **0 / 182 (0.0%)** — Strictly blank. No institutional campuses or departments were substituted.
- **Mobile Numbers:** **0 / 182 (0.0%)** — Contact enrichment not run; zero synthetic data.
- **Email Addresses:** **0 / 182 (0.0%)** — Contact enrichment not run; zero synthetic data.

### D. Identity & Collision Audit:
- **Distinct Normalized Names in Target Pool:** **177**
- **Repeated Name Groups Flagged:** **5 groups (10 records)** documented in `identity_collision_audit.csv`:
  1. `Sandhya S` (Maths rank 46, Physics rank 14)
  2. `Akarsh Sanjay Kumar K A` (Chemistry rank 2, Maths rank 37)
  3. `Monisha M` (Chemistry rank 15, Maths rank 32)
  4. `Shwetha K` (BCU rank 45, Maths rank 18)
  5. `Chandan N` (Chemistry rank 17, Maths rank 28)
- All 10 records are preserved as separate source records with distinct record IDs and flagged `POTENTIAL_NAME_COLLISION_REVIEW`. They are not silently merged based on name similarity alone.

### E. Sample Quality (50 Records):
- Exactly 50 records: 25 BCU, 25 BU.
- 50 distinct normalized candidate names (zero collisions inside the sample).
- 100% 1-to-1 linkage with `public_undergraduate_records.csv` maintaining identical `academic_evidence` and source citations.

---

## 4. Source URL Provenance & Network Status

All 4 contributing academic PDF source URLs and parent listing portals were verified live over HTTPS:

| Document / Endpoint | Live HTTP Status | Content-Length / File Size | Contributed Records |
|---|---|---|---|
| `https://bcu.ac.in/uploads/2026/08/mlist/M.Com_Merit_List_-_BCU_Students.pdf` | **200 OK** | 3,422,872 bytes | 79 Accepted BCU records (Ranks 1–79) |
| `https://bangaloreuniversity.karnataka.gov.in/uploads/media_to_upload1787824253.pdf` | **200 OK** | 545,264 bytes | 35 BU Chemistry, 97 WK records, 22 unresolved |
| `https://bangaloreuniversity.karnataka.gov.in/uploads/media_to_upload1788180811.pdf` | **200 OK** | 528,750 bytes | 51 BU Mathematics, 137 rejected OUWK |
| `https://bangaloreuniversity.karnataka.gov.in/uploads/media_to_upload1788158001.pdf` | **200 OK** | 224,333 bytes | 17 BU Physics, 13 rejected OUWK, 2 unresolved |
| `https://bcu.ac.in/index.php/academics/pg_admission` | **200 OK** | Live HTML portal | Parent listing page for BCU PG merit lists |
| `https://bangaloreuniversity.karnataka.gov.in/646/omnibus-merit-list-2026-27/en` | **200 OK** | Live HTML portal | Parent listing page for BU Omnibus merit lists |

- **Source Inventory Breakdown:**
  - Total Discovered Endpoints: **789**
  - Endpoints with Recorded HTTP Status: **44**
  - Unverified Discovered Endpoints: **745** (marked explicitly as `NO_HTTP_STATUS_RECORDED_NOT_LIVE_VERIFIED_BY_V5`)
  - Direct Record-Contributing Sources: **4 official PDFs**

---

## 5. Verification Test Suite Results

The comprehensive test suite was executed against the repository:
```
python -m unittest discover -s tests -v
```
**Results:** **45 tests passed, 0 failures, 0 errors (Ran in 4.5s)**
- `test_authorized_enrichment_v5.py`: 3 tests passed (permission gating, explicit restriction override, strict non-synthetic check).
- `test_core.py`: 12 tests passed (schema contracts, official host allowlists, reversed PDF text decoding, table extraction).
- `test_undergraduate_v2.py`: 4 tests passed (name validation, QA report, rejected schema, zero synthetic contacts).
- `test_undergraduate_v3.py`: 6 tests passed (name cleanup, rank reconciliation 1-79, unresolved records documentation).
- `test_undergraduate_v4.py`: 6 tests passed (live BCU URLs, list sections, collision handling, evidence repair).
- `test_undergraduate_v5.py`: 14 tests passed (numeric rank preservation, WK separation, balanced sample, bounded inventory claims).

---

## 6. Required Deliverables Manifest

All 12 files specified in Phase 6 have been generated in `output/undergraduate_v5/`:

1. `output/undergraduate_v5/public_undergraduate_records.csv` (182 rows, 28 columns) — Confirmed target BCU (79) and BU (103) records.
2. `output/undergraduate_v5/student_sample_50_UG.csv` (50 rows, 29 columns) — Balanced 25 BCU / 25 BU sample with 50 distinct names.
3. `output/undergraduate_v5/affiliation_pending_review.csv` (97 rows, 30 columns) — Within Karnataka (WK) candidates segregated from BU/BCU totals.
4. `output/undergraduate_v5/identity_collision_audit.csv` (10 rows, 13 columns) — Audit of 5 repeated-name groups preserved across departmental lists.
5. `output/undergraduate_v5/rank_reconciliation.csv` (79 rows, 12 columns) — Complete reconciliation of BCU ranks 1–79.
6. `output/undergraduate_v5/rejected_records.csv` (150 rows, 9 columns) — Outside university and OUWK candidates with explicit rejection reasons.
7. `output/undergraduate_v5/unresolved_records.csv` (24 rows, 8 columns) — Candidates with pending hard copies or marks cards.
8. `output/undergraduate_v5/college_master.csv` (484 rows, 17 columns) — Affiliated college directory with completeness notes.
9. `output/undergraduate_v5/source_inventory.csv` (789 rows, 15 columns) — Inventory of discovered endpoints with explicit status assessments.
10. `output/undergraduate_v5/row_level_qa_report.csv` (182 rows, 20 columns) — Comprehensive rule-by-rule QA audit across all target records.
11. `output/undergraduate_v5/quality_report.csv` (26 rows, 3 columns) — Metric-by-metric dynamic audit report.
12. `output/undergraduate_v5/RUN_REPORT_FINAL.md` — Complete, detailed markdown execution and data quality report.
