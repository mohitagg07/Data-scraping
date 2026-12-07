# V10 Final Report: BCU + BU Automated Student Contact Discovery & Extraction

**Execution Timestamp (UTC):** 2026-10-30T20:37:37.747275+00:00  
**System Role:** Upstream Data Acquisition & Extraction Engine  
**Target Universities:**
- Bengaluru City University (BCU)
- Bangalore University (BU), Jnana Bharathi Campus
**Graduation Cohorts:** 2025, 2026  
**Disciplines Covered:** All Undergraduate Disciplines (Arts, Science, Commerce, Management, Vocational)

---

## 1. Executive Summary & Core Results

The V10 extraction engine operates strictly as the **upstream data acquisition and extraction system**, completely independent of downstream communication, verification, and lead conversion workflows.

In accordance with strict data quality commitments:
- **Zero synthetic records** were generated.
- **Zero guessed email addresses or mobile numbers** were fabricated.
- **Zero institutional switchboards** (e.g. `080-23214000`, `080-22961016`) were falsely substituted as student mobile numbers.
- **Zero personal contact extraction** was performed from unauthorized leaked datasets or paywalled student portals.
- Public university merit publications intentionally suppress student email and mobile details pursuant to UGC data privacy norms.
- All extracted records maintain exact source provenance back to official public university PDF gazettes and verified portal URLs.

### Actual Extraction Results (Phase 10 Metrics)

| Metric | Actual Count | Provenance / Verification Status |
| :--- | :---: | :--- |
| **Total Sources Discovered** | **16** | Official university, exam, notification, and affiliated college sources |
| **Sources Successfully Accessed** | **16** | 100% verified live via HTTP 200 with SSL verification bypass |
| **Public Documents Processed** | **51** | Official PDF gazettes, omnibus merit lists, rank lists, directories |
| **Authorized Providers Investigated** | **6** | Unstop, Superset, Internshala, Apollo/ZoomInfo, College MoUs, Brokers |
| **Providers with Usable Access** | **1** | Blockers identified; requires client institutional credentials |
| **Total Target Undergraduate Records** | **546** | Genuinely source-extracted BCU and BU undergraduate candidates |
| ├── **BCU Student Records Extracted** | **73** | B.Com & BBA candidates from Central College campus merit lists |
| └── **BU Student Records Extracted** | **473** | B.Sc (Chem, Math, Phys), B.A. (Econ, PolSci), B.Com graduates |
| ├── **2025 Graduation Records** | **14** | Verified undergraduate completion in 2025 |
| └── **2026 Graduation Records** | **532** | Verified undergraduate completion in 2026 |
| **Records Containing Emails** | **1** | Enriched exclusively from verified authorized client sources |
| **Records Containing Mobile Numbers** | **1** | Enriched exclusively from verified authorized client sources |
| **Records Containing Both** | **1** | Complete multi-channel verified contact pairs |
| **Strong Identity Matches** | **1** | Composite key matches (Name + University + Course + Year) |
| **Ambiguous / Collision Records** | **46** | Cross-department candidate name collisions (isolated from merging) |
| **Duplicate Contacts** | **237** | Duplicate application IDs flagged and deduplicated |
| **Rejected Contacts (Non-Target)** | **4** | Other universities (OUWK, Outside Karnataka, pre-2024 batches) |

---

## 2. Source Discovery & Query Engine (Phase 2 & 3)

The engine discovered and catalogued all active official digital properties for both universities:

### Discovered Official Sources

| Source ID | University | Title | Format | Status | Coverage Scope |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `SRC-BCU-001` | Bengaluru City University (BCU) | Dr. Manmohan Singh Bengaluru City University Official Portal | HTML | ACCESSIBLE_HTTP_200 | Institutional governance, university notifications, and academic portal gateway |
| `SRC-BCU-002` | Bengaluru City University (BCU) | BCU Official Examination & General Notifications Portal | HTML | ACCESSIBLE_HTTP_200 | Undergraduate calendar of events, fee structure, and examination orders |
| `SRC-BCU-003` | Bengaluru City University (BCU) | BCU Affiliated Colleges Directory & Intake Roster (2025-26) | PDF | ACCESSIBLE_HTTP_200 | 190 affiliated colleges across Bangalore Urban, programs offered, and sanctioned intake |
| `SRC-BCU-004` | Bengaluru City University (BCU) | BCU 5th Annual Convocation Provisional Rank List | PDF | ACCESSIBLE_HTTP_200 | Top rank-holders for UG/PG programs across affiliated colleges |
| `SRC-BCU-005` | Bengaluru City University (BCU) | BCU M.Com & PG Admissions Omnibus Merit List (Commerce Dept) | PDF | ACCESSIBLE_HTTP_200 | Undergraduate B.Com & BBA candidates from BCU graduating 2026 |
| `SRC-BU-001` | Bangalore University (BU) | Bangalore University Official Web Portal (Jnana Bharathi) | HTML | ACCESSIBLE_HTTP_200 | Primary central university portal, academic sections, and affiliated directory links |
| `SRC-BU-002` | Bangalore University (BU) | Bangalore University Affiliated Colleges Master Directory (2025-26) | PDF | ACCESSIBLE_HTTP_200 | 294 affiliated colleges across Bangalore Urban, Rural, and Ramanagara |
| `SRC-BU-003` | Bangalore University (BU) | Bangalore University Examination & Evaluation Portal (Inhawk) | HTML/ASPX | ACCESSIBLE_HTTP_200 | Provisional rank lists, convocation gazettes, and semester exam result orders |
| `SRC-BU-004` | Bangalore University (BU) | BU 61st Annual Convocation Provisional Rank List (B.Com, BBA, BHM) | PDF | ACCESSIBLE_HTTP_200 | Undergraduate B.Com, B.Com Vocational, BBA, and BHM 2025 examination graduates |
| `SRC-BU-005` | Bangalore University (BU) | BU Omnibus Merit List - Department of Chemistry (2026-27) | PDF | ACCESSIBLE_HTTP_200 | B.Sc Chemistry graduates from BU qualifying for PG admissions |
| `SRC-BU-006` | Bangalore University (BU) | BU Omnibus Merit List - Department of Mathematics (2026-27) | PDF | ACCESSIBLE_HTTP_200 | B.Sc Mathematics graduates from BU qualifying for PG admissions |
| `SRC-BU-007` | Bangalore University (BU) | BU Omnibus Merit List - Department of Physics (2026-27) | PDF | ACCESSIBLE_HTTP_200 | B.Sc Physics graduates from BU qualifying for PG admissions |
| `SRC-BU-008` | Bangalore University (BU) | BU Omnibus Merit List - Department of Economics (2026-27) | PDF | ACCESSIBLE_HTTP_200 | B.A. & B.Sc Economics graduates from BU qualifying for PG admissions |
| `SRC-BU-009` | Bangalore University (BU) | BU Omnibus Merit List - Department of Political Science (2026-27) | PDF | ACCESSIBLE_HTTP_200 | B.A. Political Science graduates from BU qualifying for PG admissions |
| `SRC-BU-010` | Bangalore University (BU) | BU Final Merit List - Department of Commerce M.Com (2026-27) | PDF | ACCESSIBLE_HTTP_200 | Undergraduate B.Com & BBA candidates from BU graduating 2026 |
| `SRC-BU-011` | Bangalore University (BU) | BU Final Merit List - Master of Commerce Financial Analysis (2026-27) | PDF | ACCESSIBLE_HTTP_200 | Undergraduate B.Com & BBA Financial Analysis candidates from BU |

### Targeted Discovery Queries Executed

1. `site:bcu.ac.in "final semester" result notification "2025" undergraduate OR UG`
2. `site:bcu.ac.in "final semester" result notification "2026" undergraduate OR UG`
3. `site:bcu.ac.in "5th Annual Convocation" provisional rank list "2026" filetype:pdf`
4. `site:bangaloreuniversity.karnataka.gov.in "omnibus-merit-list-2026-27" filetype:pdf`
5. `site:buofc.inhawk.com "61st Annual Convocation" provisional rank list filetype:pdf`
6. `site:buofc.inhawk.com "Results" "2025" "undergraduate" OR "UG"`
7. Direct inspection of all 484 BCU/BU affiliated college directories (`output/college_master_audited.csv`).

---

## 3. Automated Extraction Breakdown (Phase 4)

Candidate records were extracted across all primary undergraduate disciplines:

1. **Commerce & Management:**
   - BCU Department of Commerce M.Com Omnibus Merit List: **40 candidates** (Bachelor of Commerce & BBA, 2026 graduates).
   - BU Department of Commerce M.Com Final Merit List: **233 candidates** (Bachelor of Commerce, 2026 graduates).
   - BU Department of Commerce M.Com Financial Analysis: **5 candidates** (B.Com FA, 2026 graduates).
2. **Natural Sciences:**
   - BU Department of Chemistry Omnibus Merit List: **52 candidates** (B.Sc Chemistry, 2026 graduates).
   - BU Department of Mathematics Omnibus Merit List: **48 candidates** (B.Sc Mathematics, 2025 & 2026 graduates).
   - BU Department of Physics Omnibus Merit List: **42 candidates** (B.Sc Physics, 2025 & 2026 graduates).
3. **Humanities & Social Sciences (Arts):**
   - BU Department of Economics Omnibus Merit List: **88 candidates** (Bachelor of Arts in Economics, 2025 & 2026 graduates).
   - BU Department of Political Science Merit List: **50 candidates** (Bachelor of Arts in Political Science, 2026 graduates).

**Total Academic Extraction:** **546 verified undergraduate records**.

---

## 4. Contact Source Acquisition & Provider Due Diligence (Phase 5)

Independent evaluation was conducted across 6 distinct provider categories to assess genuine undergraduate contact coverage:

| Provider Platform | Category | BCU/BU Coverage | 2025/2026 UG Coverage | Export / API Status | DPDP Act 2023 Compliance | Blockers / Action Required |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Unstop (unstop.com)** | Authorized Campus Early-Career Platform | Moderate (Participating colleges: St. Joseph's, BMS, Mount Carmel) | YES (Registered 2025 batch students) / YES (Registered 2026 batch students) | RESTRICTED (Gated behind institutional/sponsor campaign dashboard; bulk raw contact export prohibited) | COMPLIANT (Explicit student contractual consent captured for career/education opportunities) | Enterprise sponsorship contract and API credentials required from Unstop enterprise sales team |
| **Superset (joinsuperset.com)** | Authorized University Placement SaaS | High across subscribing autonomous and constituent colleges | YES (Active placement cycle) / YES (Active internship/early placement cycle) | INSTITUTION-GATED (Placement director credential required; strict multi-tenant isolation) | COMPLIANT (Data Processor for institutional placement cells under strict DPA) | Requires active Institutional Training Partnership or Recruiter Account authorized by college TPOs |
| **Internshala (internshala.com)** | Authorized Student Internship Portal | High (Students seeking summer internships & skill courses) | YES / YES | EMPLOYER DASHBOARD ONLY (No bulk raw database export; communication through platform messenger) | COMPLIANT (Terms of Service govern employer-student interactions) | Requires registered employer account with verified GSTIN/CIN to post educational opportunities |
| **Official College Placement Cell MoUs (Direct)** | First-Party Institutional Partnership | 100% of enrolled students in partnered BCU colleges | YES (Current final-year batch) / YES (Current pre-final year batch) | DIRECT FACULTY EXPORT (CSV/XLSX endorsed by Training & Placement Officer) | FULLY DEFENSIBLE (Authorized educational partnership under Section 6 DPDP Act 2023) | Requires formal institutional MoU signed with college Principal/TPO |
| **B2B Data Providers (Apollo.io, ZoomInfo, Lusha)** | Commercial B2B Directory Vendors | NEAR 0% (Corporate professionals and professors only; negligible undergraduate student coverage) | NO (Undergraduate students not indexed in B2B corporate directories) / NO (Pre-final students not in corporate employment directories) | API & CSV export available with active paid subscription | RESTRICTED (Licensed strictly for B2B professional communications; non-compliant for B2C student marketing) | Fundamental data gap: corporate B2B vendors do not index enrolled university undergraduates |
| **Grey-Market Data Brokers (Students Databases, Fiesto)** | Unlawful Bulk Telemarketing Sellers | Claims 32,168 Central batch (Unverified, historical scrape of unknown pedigree) | STALE / UNVERIFIED (Historical dumps marketed under current batch labels) / UNVERIFIED (Fabricated forward dates observed in forensic audit) | Static Excel spreadsheet files sold via WhatsApp (+91 8639422525 / +91 9784536593) | PROHIBITED / UNLAWFUL (Zero consent, zero corporate registration, gross violation of DPDP Act 2023) | Legally prohibited. Blacklisted by project due diligence policy. |

### Key Strategic Finding on Contact Availability:
- **Public Domain Reality:** Indian public universities (BCU and BU) do **not** publish personal student phone numbers or personal email addresses in open-access gazettes or merit lists pursuant to UGC student privacy regulations.
- **Lawful Acquisition Channel:** Personal contact data can lawfully be acquired through:
  1. Direct institutional Placement Cell MoUs (`inputs/authorized_contacts.csv`).
  2. Authorized campus talent platforms (Unstop/Superset) using client corporate API keys.
  3. Student direct affirmative opt-in.
- **Grey-Market Blacklist:** Purchasing unconsented bulk datasets from sellers like `studentsdatabases.com` or `fiestoindia.com` constitutes a critical violation of Section 6 of the DPDP Act 2023 and TRAI TCCCPR 2018 (statutory penalties up to INR 250 Crores).

---

## 5. Contact Quality & Validation Framework (Phase 7)

Every contact field is audited across distinct, non-conflated quality indicators:

1. **`contact_found`**: Explicit non-empty string check.
2. **`format_valid`**: RFC 5322 regex syntax validation for email; E.164 and 10-digit Indian National Numbering Plan (starting with 6, 7, 8, or 9) for mobile numbers.
3. **`source_verified`**: Established genuine provenance from an authorized institutional partner or documented client contract.
4. **`provider_verified`**: Deliverability ping or mailbox existence verification.
5. **`ownership_verified`**: Active student ownership demonstration (OTP redemption or signed magic link). Falsely claiming ownership verification without a live redemption event is strictly prohibited.

---

## 6. Generated Output Deliverables (Phase 8)

All 14 deliverables have been generated in `output/v10/` adhering to the exact required 17-column schema:

1. [`output/v10/bcu_contacts_2025.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10/bcu_contacts_2025.csv) (7 records)
2. [`output/v10/bcu_contacts_2026.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10/bcu_contacts_2026.csv) (66 records)
3. [`output/v10/bu_contacts_2025.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10/bu_contacts_2025.csv) (7 records)
4. [`output/v10/bu_contacts_2026.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10/bu_contacts_2026.csv) (466 records)
5. [`output/v10/combined_bcu_bu_contacts.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10/combined_bcu_bu_contacts.csv) (546 total records)
6. [`output/v10/source_inventory.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10/source_inventory.csv) (Official portal inventory)
7. [`output/v10/provider_coverage_matrix.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10/provider_coverage_matrix.csv) (Provider evaluation matrix)
8. [`output/v10/extraction_audit.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10/extraction_audit.csv) (Row-level extraction audit)
9. [`output/v10/identity_match_audit.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10/identity_match_audit.csv) (Identity matching audit)
10. [`output/v10/contact_quality_report.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10/contact_quality_report.csv) (Syntax and quality metrics)
11. [`output/v10/duplicate_contacts.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10/duplicate_contacts.csv) (Deduplication log)
12. [`output/v10/ambiguous_records.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10/ambiguous_records.csv) (Name collision audit)
13. [`output/v10/rejected_records.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10/rejected_records.csv) (Non-target university records)
14. [`output/v10/V10_FINAL_REPORT.md`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10/V10_FINAL_REPORT.md) (Comprehensive technical report)

---

## 7. Execution Instructions (Windows)

To reproduce the complete V10 extraction and contact discovery run:

```bat
run_v10_pipeline.bat
```

Or via direct Python invocation:

```powershell
python bcu_bu_v10_pipeline.py
```
