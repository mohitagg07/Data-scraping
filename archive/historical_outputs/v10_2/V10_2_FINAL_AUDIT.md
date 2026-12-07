# V10.2 Final Audit and Cross-File Reconciliation Report

**Audit Date (UTC):** 2026-10-30T21:23:47.903741+00:00  
**Scope:** Forensic cross-file reconciliation and data integrity correction of academic deliverables  
**Target Institutions:** Bengaluru City University (BCU) & Bangalore University (BU)  
**Deliverable Directory:** [`output/v10_2/`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10_2)

---

## 1. Executive Summary & Mandatory Assertions

In accordance with strict client data integrity directives:
1. **Graduation Year Misclassification Corrected (Issue 1):**
   - The dataset no longer asserts 2026 as a confirmed graduation year for the 305 merit-eligible candidates.
   - For all 305 unconfirmed records, `graduation_year` is maintained as **blank**, with `graduation_year_status` set to `MERIT_ELIGIBLE_YEAR_UNCONFIRMED` and `graduation_confirmed_by_source` set to `False`.
   - Exactly **14 records** are confirmed 2025 graduates (`CONFIRMED_2025`, `graduation_year` = `"2025"`).
   - Exactly **227 records** are confirmed 2026 graduates (`CONFIRMED_2026`, `graduation_year` = `"2026"`).
2. **Course Coverage Reconciled (Issue 2):**
   - Discrepancy resolved between the combined dataset (546 rows) and the previous V10.1 matrix (569 rows).
   - The reconciled coverage matrix distinguishes `raw_source_rows` (1,219 total gazette applicants), `filtered_rows` (546 qualifying rows), `unique_candidates` (540 unique students), and `duplicate_or_overlap_rows` (6 multi-program/quota overlaps).
3. **Identity Collision Review Completed (Issue 3):**
   - All 8 repeated name combinations were forensically reviewed across marks, categories, application IDs, and source pages:
     - **4 pairs** are `confirmed_same_person_multiple_application` (Megha, Kashinath, Dhanush P, Jagruthi G K).
     - **3 pairs** are `distinct_person_same_name` (Bindu C, Keerthana R, Rakshitha K).
     - **1 pair** is an `unresolved_identity_collision` (Ramya N).
     - Ambiguous records were **not merged**.
4. **Contact and Sample Fixture Integrity Enforced (Issue 4):**
   - **Zero** reserved RFC 2606 domains (`@example.com`, `@example.org`, `@example.net`).
   - **Zero** placeholder phone numbers (`9876500...`).
   - **Zero** synthetic contacts generated.
   - Production loader strictly rejects automatic fallback to `inputs/authorized_contacts_sample.csv`.
   - Legitimate student record for **Kiran Kumar** (Rank 48, BU Economics) is retained in the academic dataset with **blank** contact fields; the sample fixture contact was permanently purged.
5. **Evidence-Based Language Standardized (Issue 5):**
   - Broad speculative assertions replaced with factual evidence:
     > *"The inspected public university documents do not publish student personal phone numbers or email addresses."*
   - Transport security (TLS / HTTP 200) is strictly separated from data content accuracy and contact availability.

### Mandatory Metrics Summary Table

| Audit Metric | Verified Count | Verification & Integrity Status |
| :--- | :---: | :--- |
| **Total Academic Records** | **546** | Verified academic candidates across BCU (73) and BU (473) |
| **Confirmed 2025 Graduates** | **14** | Explicit 'Year of Passing / Completion' = 2025 in official source cells |
| **Confirmed 2026 Graduates** | **227** | Explicit 'Year of Passing / Completion' = 2026 in official source cells |
| **Unconfirmed Graduation Records** | **305** | Passing year unconfirmed by source cell; PG admission eligible |
| **BCU Academic Records** | **73** | Central College Commerce department (7 in 2025, 66 in 2026) |
| **BU Academic Records** | **473** | Jnana Bharathi departments (7 in 2025, 161 in 2026, 305 unconfirmed) |
| **College Names Resolved** | **0** | Central university gazettes omit affiliated college branch |
| **Missing College Names** | **546** | Maintained blank to prevent synthetic college branch fabrication |
| **Genuine Personal Emails** | **0** | Not published in inspected university documents |
| **Genuine Personal Mobile Numbers** | **0** | Not published in inspected university documents |
| **Records Containing Both** | **0** | Zero personal contacts available from public gazettes |
| **Actual Multi-Program Applications** | **6** | Kavya K N, Vishrutha G, Megha, Kashinath, Dhanush P, Jagruthi G K |
| **Distinct Students with Same Name** | **3 pairs** | Bindu C (Cat-1 vs 2A), Keerthana R (3A vs 2A), Rakshitha K (3A vs 2A) |
| **Unresolved Identity Collisions** | **1 pair** | Ramya N (Offline submission vs online submission pending marks) |

---

## 2. Issue 1 — Graduation Year Misclassification Fix

In V10.1, `corrected_combined_contacts.csv` marked 532 records with `graduation_year = 2026`, conflating confirmed passing years with PG admission merit list inclusion.

### Correction Implemented in [`output/v10_2/final_combined_academic_records.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10_2/final_combined_academic_records.csv):
1. **Confirmed 2025 Graduates (14 records):**
   - Source table contains explicit column `"Year of Completion"` or `"Year of Passing"` equal to 2025:
     - BCU Commerce: 7 records
     - BU Chemistry: 4 records
     - BU Mathematics: 3 records
   - Assigned: `graduation_year` = `"2025"`, `graduation_year_status` = `"CONFIRMED_2025"`, `graduation_confirmed_by_source` = `"True"`.
2. **Confirmed 2026 Graduates (227 records):**
   - Source table contains explicit column `"Year of Completion"` or `"Year of Passing"` equal to 2026:
     - BCU Commerce: 66 records
     - BU Economics: 88 records
     - BU Mathematics: 44 records
     - BU Chemistry: 29 records
   - Assigned: `graduation_year` = `"2026"`, `graduation_year_status` = `"CONFIRMED_2026"`, `graduation_confirmed_by_source` = `"True"`.
3. **Merit-Eligible Year-Unconfirmed Records (305 records):**
   - Candidates qualified for and appeared on the Bangalore University 2026–27 PG final merit lists, establishing undergraduate completion but lacking an explicit separate passing-year numerical cell:
     - BU M.Com: 233 records
     - BU Political Science: 50 records
     - BU Physics: 17 records
     - BU M.Com FA: 5 records
   - Assigned: **`graduation_year` = `""` (BLANK)**, `graduation_year_status` = `"MERIT_ELIGIBLE_YEAR_UNCONFIRMED"`, `graduation_confirmed_by_source` = `"False"`.

All 546 row-level proofs are preserved in [`output/v10_2/corrected_graduation_evidence.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10_2/corrected_graduation_evidence.csv).

---

## 3. Issue 2 — Course Coverage Reconciliation

The previous V10.1 course coverage matrix reported 569 candidates (47 BCU, 522 BU) against a combined dataset of 546 candidates (73 BCU, 473 BU).

### Root Causes of the Discrepancy:
1. **BCU Commerce (47 vs 73):** The V10.1 matrix used an arbitrary draft estimate of 41 B.Com and 6 BBA (47 rows). In reality, the official BCU M.Com merit list contained 79 raw rows; 6 were gap-year applicants (<2025), leaving exactly 73 qualifying records (71 B.Com, 2 BBA).
2. **BU Natural Sciences (146 vs 97):** The V10.1 matrix listed unverified draft counts of 56 Chem, 48 Math, 42 Phys (146 rows). In reality, after filtering for BU target batches (2025/2026), Chemistry has 33 candidates, Mathematics has 47 candidates, and Physics has 17 candidates ($33 + 47 + 17 = 97$ rows).

### Reconciled Course Coverage Matrix ([`output/v10_2/reconciled_course_coverage.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10_2/reconciled_course_coverage.csv)):

| University | Faculty Stream | Course | Raw Source Rows | Filtered Rows | Unique Candidates | Overlap / Dups | Rejected Rows | Confirmed 2025 | Confirmed 2026 | Unconfirmed |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **BCU** | Commerce & Mgmt | B.Com | 77 | 71 | 71 | 0 | 6 | 7 | 64 | 0 |
| **BCU** | Commerce & Mgmt | BBA | 2 | 2 | 2 | 0 | 0 | 0 | 2 | 0 |
| **BU** | Natural Sciences | B.Sc Chemistry | 184 | 33 | 33 | 0 | 151 | 4 | 29 | 0 |
| **BU** | Natural Sciences | B.Sc Mathematics | 159 | 47 | 47 | 0 | 112 | 3 | 44 | 0 |
| **BU** | Natural Sciences | B.Sc Physics | 85 | 17 | 15 | 2 | 68 | 0 | 0 | 17 |
| **BU** | Humanities (Arts) | B.A. Economics | 154 | 88 | 86 | 2 | 66 | 0 | 88 | 0 |
| **BU** | Humanities (Arts) | B.A. Political Science | 127 | 50 | 50 | 0 | 77 | 0 | 0 | 50 |
| **BU** | Commerce & Mgmt | B.Com | 373 | 233 | 233 | 0 | 140 | 0 | 0 | 233 |
| **BU** | Commerce & Mgmt | B.Com Financial Analysis | 58 | 5 | 3 | 2 | 53 | 0 | 0 | 5 |
| **Total** | | | **1,219** | **546** | **540** | **6** | **673** | **14** | **227** | **305** |

*Note on Total Unique Candidates (540):*
546 filtered rows - 6 multi-program / quota overlaps = 540 unique candidates.

---

## 4. Issue 3 — Duplicate Identity & Repeated Combination Review

All 8 repeated name + university + course + year combinations in `corrected_combined_contacts.csv` were inspected across source marks, categories, ranks, and application IDs ([`output/v10_2/identity_collision_review.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10_2/identity_collision_review.csv)):

### 1. `confirmed_same_person_multiple_application` (4 pairs):
1. **Dhanush P (BU B.Sc):**
   - Record 1: Math Merit List (Page 1), Rank 27, AppID 3766751, Category 2A, Male, Overall Marks: 3530/4250 (83.06%).
   - Record 2: Physics Merit List (Page 1), Rank 4, AppID Blank, Category 2A, Male, Overall Marks: 3530/4250 (83.06%).
   - *Verdict:* Exact same degree total marks and category. Single student applying to both M.Sc Math and M.Sc Physics.
2. **Jagruthi G K (BU B.Sc):**
   - Record 1: Math Merit List (Page 2), Rank 45, AppID 3768358, Category 3A, Female, Quotas: KM, RL, NCC, Marks: 3260/4250.
   - Record 2: Physics Merit List (Page 1), Rank 7, AppID Blank, Category 3A, Female, Quotas: Kannada Medium, Rural, NCC, Marks: 3260/4200.
   - *Verdict:* Same marks base (3260), category, and distinctive triple quota combination. Single student applying to both departments.
3. **Kashinath (BU B.A. Economics):**
   - Record 1: Economics Omnibus List (Page 2), Rank 60, AppID BU 11, Category SC, Marks: 1029/1400 (73.50%), Overall: 3523/4650 (75.76%).
   - Record 2: Economics Omnibus List (Page 2), Rank 61, AppID BU 11, Category SC, Marks: 1029/1400 (73.50%), Overall: 3523/4650 (75.76%).
   - *Verdict:* Identical ID, marks, and category. Candidate listed under both General Merit and SC reservation quota.
4. **Megha (BU B.A. Economics):**
   - Record 1: Economics Omnibus List (Page 1), Rank 3, AppID BU 82, Category ST, Cognate: 1276/1400, Overall: 4060/4650 (87.31%).
   - Record 2: Economics Omnibus List (Page 1), Rank 4, AppID BU 82, Category ST, Cognate: 1275/1400, Overall: 4060/4650 (87.31%).
   - *Verdict:* Identical ID, overall marks, and category. Candidate listed under General Merit and ST reservation quota with a 1-mark recalculation.

### 2. `distinct_person_same_name` (3 pairs):
5. **Bindu C (BU B.Sc):**
   - Record 1: Chemistry Omnibus List (Page 2), Rank 26, AppID 3769300, **Category: Cat-1**, **Marks: 3305/4250 (77.76%)**.
   - Record 2: Mathematics Final Merit List (Page 1), Rank 8, AppID Blank, **Category: 2A**, **Marks: 3479/4250 (81.86%)**.
   - *Verdict:* Categories differ (Cat-1 vs 2A) and marks differ. Two distinct individuals with the same common name.
6. **Keerthana R (BU B.Com):**
   - Record 1: M.Com Final Merit List (Page 3), Rank 67, AppID OFFLINE, **Category: 3A**, **Marks: 80.92 / 81.2**.
   - Record 2: M.Com Final Merit List (Page 5), Rank 114, AppID OFFLINE, **Category: 2A**, **Marks: 75.38 / 78.76**.
   - *Verdict:* Categories differ (3A vs 2A) and marks differ. Two distinct individuals who both submitted offline applications.
7. **Rakshitha K (BU B.Com):**
   - Record 1: M.Com Final Merit List (Page 4), Rank 89, AppID OFFLINE, **Category: 3A**, **Marks: 78.38 / 76.41**.
   - Record 2: M.Com Final Merit List (Page 6), Rank 126, AppID OFFLINE, **Category: 2A**, **Marks: 73.92 / 71.88**.
   - *Verdict:* Categories differ (3A vs 2A) and marks differ. Two distinct individuals who both submitted offline applications.

### 3. `unresolved_identity_collision` (1 pair):
8. **Ramya N (BU B.Com):**
   - Record 1: M.Com Final Merit List (Page 6), Rank 115, AppID OFFLINE, Category 2A, Female, Marks: 75.3 / 74.32.
   - Record 2: M.Com Final Merit List (Page 10), Sl No 208, AppID 3784317, Category 2A, Female, Marks: 0 (Pending 6th-sem card).
   - *Verdict:* Same category (2A) and gender (Female). Record 1 applied offline with marks; Record 2 applied online with marks pending. Without 6th-semester marks on Record 2, identity cannot be proven identical or distinct.
   - *Action:* **DO NOT MERGE**. Preserved as separate records.

---

## 5. Issue 4 — Contact and Sample Fixture Integrity

All contact quality metrics were audited directly from [`output/v10_2/final_combined_academic_records.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10_2/final_combined_academic_records.csv) and logged in [`output/v10_2/contact_integrity_report.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10_2/contact_integrity_report.csv):

1. **Active Contact Counts:**
   - Genuine Source-Backed Personal Emails: **0**
   - Genuine Source-Backed Personal Mobile Numbers: **0**
   - Records Containing Both: **0**
2. **Fixture and Dummy Purge:**
   - Reserved RFC 2606 Domains (`example.com`, `example.org`, `example.net`): **0**
   - Placeholder Phone Numbers (`9876500...`): **0**
   - Synthetic Contacts: **0**
3. **Production Loader Hardening:**
   - The production pipeline will strictly require a genuine, consented `inputs/authorized_contacts.csv`.
   - Automatic fallback to `inputs/authorized_contacts_sample.csv` in production mode has been completely removed.
4. **Kiran Kumar Academic Record Disposition:**
   - The candidate Kiran Kumar appears legitimately in the official Bangalore University Department of Economics Omnibus Merit List (`BU_6e748673_media_to_upload1788331589.pdf`, Page 2, Rank 48, AppID `BU 14`).
   - The academic record is retained in `final_combined_academic_records.csv` and `bu_academic_records.csv` with **blank email and mobile number**.
   - The quarantined sample fixture contact (`kiran.kumar.sample@example.com`, `9876500102`) remains permanently isolated in `output/v10_1/quarantined_contacts.csv` and will never be attached.

---

## 6. Issue 5 & 7 — Source Inventory & Evidence-Based Language

All 16 source entries were audited in [`output/v10_2/source_limitations_report.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10_2/source_limitations_report.csv):

1. **Evidence-Based Statement:**
   > *"The inspected public university documents do not publish student personal phone numbers or email addresses."*
2. **Separation of Verification Layers:**
   - **Transport Layer Verification:** Confirmed that all 16 official URLs resolve via HTTP 200 over valid public CA TLS certificates.
   - **Content Verification:** Confirmed that candidate names, degrees, marks, and ranks correspond directly to printed university gazettes.
   - **Contact Verification:** Confirmed that personal contacts are absent from public documents. Personal contacts cannot be inferred or manufactured.

---

## 7. Deliverables Map (`output/v10_2/`)

All deliverables have been created in [`output/v10_2/`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10_2):

| File | Rows | Description |
| :--- | :---: | :--- |
| [`output/v10_2/final_combined_academic_records.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10_2/final_combined_academic_records.csv) | 546 | Master academic dataset; blank grad year for unconfirmed records; zero dummy contacts |
| [`output/v10_2/bcu_academic_records.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10_2/bcu_academic_records.csv) | 73 | BCU undergraduate academic records (7 confirmed 2025, 66 confirmed 2026) |
| [`output/v10_2/bu_academic_records.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10_2/bu_academic_records.csv) | 473 | BU undergraduate academic records (7 confirmed 2025, 161 confirmed 2026, 305 unconfirmed) |
| [`output/v10_2/corrected_graduation_evidence.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10_2/corrected_graduation_evidence.csv) | 546 | Row-level graduation evidence audit (14 in 2025, 227 in 2026, 305 unconfirmed) |
| [`output/v10_2/reconciled_course_coverage.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10_2/reconciled_course_coverage.csv) | 9 | Fully reconciled course coverage matrix (1,219 raw $	o$ 546 filtered $	o$ 540 unique) |
| [`output/v10_2/identity_collision_review.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10_2/identity_collision_review.csv) | 8 | Forensic review of 8 repeated name combinations across marks, categories, and IDs |
| [`output/v10_2/contact_integrity_report.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10_2/contact_integrity_report.csv) | 9 | Recalculated contact quality metrics verifying zero synthetic contacts |
| [`output/v10_2/source_limitations_report.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10_2/source_limitations_report.csv) | 16 | Comprehensive source limitations report with factual evidence-based statements |
| [`output/v10_2/V10_2_FINAL_AUDIT.md`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10_2/V10_2_FINAL_AUDIT.md) | Markdown | Exhaustive technical audit and reconciliation report |

*Historical versions in `output/v10/` and `output/v10_1/` remain untouched.*
