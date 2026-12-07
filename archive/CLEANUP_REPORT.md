# Project Directory Cleanup & Output Archive Report

**Date:** October 31, 2026  
**Scope:** V1–V10.6 historical output sanitization, dependency mapping, and safe archival ahead of V10.7 development.  
**Active Output Directory:** [`output/v10_7/`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10_7)  
**Rollback Reference Directory:** [`output/v10_6/`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10_6)  
**Historical Output Archive:** [`archive/historical_outputs/`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/archive/historical_outputs)  

---

## 1. Summary of Actions Taken

Before beginning V10.7 development, the repository `output/` directory was audited for obsolete historical artifacts. Rather than deleting historical milestones, obsolete outputs have been relocated to `archive/historical_outputs/`. All active dependencies, rollback assets, source datasets, and master files were strictly preserved.

- **Total Historical Output Folders Archived:** 13
- **Total Legacy Files Archived:** 2
- **Subdirectories Retained in `output/`:** 5 (`v10_7`, `v10_6`, `v10_5`, `undergraduate_v6`, `pdfs`)
- **Regression Test Pass Rate Post-Cleanup:** 160 / 160 tests passed (100%)

---

## 2. Items Moved to `archive/historical_outputs/`

The following 15 obsolete historical output directories and files were moved to [`archive/historical_outputs/`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/archive/historical_outputs):

| # | Item Name | Historical Description | Relocation Path |
| :-: | :--- | :--- | :--- |
| 1 | `undergraduate_v2/` | Early UG scraper iteration 2 outputs | `archive/historical_outputs/undergraduate_v2/` |
| 2 | `undergraduate_v3/` | Early UG scraper iteration 3 outputs | `archive/historical_outputs/undergraduate_v3/` |
| 3 | `undergraduate_v4/` | Early UG scraper iteration 4 outputs | `archive/historical_outputs/undergraduate_v4/` |
| 4 | `undergraduate_v5/` | V5 undergraduate pipeline outputs | `archive/historical_outputs/undergraduate_v5/` |
| 5 | `undergraduate_v7_enrichment/` | V7 contact enrichment trial outputs | `archive/historical_outputs/undergraduate_v7_enrichment/` |
| 6 | `undergraduate_v8_enrichment/` | V8 licensed provider trial outputs | `archive/historical_outputs/undergraduate_v8_enrichment/` |
| 7 | `v10/` | V10 raw contact discovery outputs | `archive/historical_outputs/v10/` |
| 8 | `v10_1/` | V10.1 independent audit outputs | `archive/historical_outputs/v10_1/` |
| 9 | `v10_2/` | V10.2 cross-file reconciliation outputs | `archive/historical_outputs/v10_2/` |
| 10 | `v10_3/` | V10.3 student enrichment outputs | `archive/historical_outputs/v10_3/` |
| 11 | `v10_4/` | V10.4 audit deliverables | `archive/historical_outputs/v10_4/` |
| 12 | `contact_source_forensics/` | Historical forensics matrix & checklist | `archive/historical_outputs/contact_source_forensics/` |
| 13 | `lead_acquisition/` | Obsolete batch-run mirrored output folder | `archive/historical_outputs/lead_acquisition/` |
| 14 | `RUN_REPORT_V1_LEGACY.md` | Obsolete V1 legacy run markdown report | `archive/historical_outputs/RUN_REPORT_V1_LEGACY.md` |
| 15 | `student_sample_with_contacts.csv` | Obsolete sample containing synthetic contacts | `archive/historical_outputs/student_sample_with_contacts.csv` |

---

## 3. Items Retained in `output/` & Dependencies Preventing Removal

In strict adherence to instructions, the following items were retained in `output/` due to active code, test, and rollback requirements:

| Retained Item | Reason for Retention | Active Dependencies / Code Calling It |
| :--- | :--- | :--- |
| **`output/v10_7/`** | **Active Output Directory** | Created and populated by [`bcu_bu_v10_7_pipeline.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/bcu_bu_v10_7_pipeline.py) and [`v10_7_engine/lead_acquisition.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/v10_7_engine/lead_acquisition.py). Contains client deliverable `client_leads.csv`. |
| **`output/v10_6/`** | **Rollback Reference** | Preserved per Rule 7 as the verified rollback baseline (`student_contacts.csv`, `tpo_distribution_guide.csv`, `V10_6_CONTACT_REPORT.md`). |
| **`output/v10_5/`** | **Active Code Dependency** | Required by [`v10_6_engine/contact_acquisition.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/v10_6_engine/contact_acquisition.py) (line 39) for loading `unique_student_candidates.csv` and `opt_in_campaign_template.html`. |
| **`output/undergraduate_v6/`** | **Active Code Dependency** | Required by [`lead_acquisition/academic_discovery.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/lead_acquisition/academic_discovery.py) (`public_undergraduate_records.csv`) and asserted by [`tests/test_lead_acquisition_pipeline.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/tests/test_lead_acquisition_pipeline.py) (lines 441-445). |
| **`output/pdfs/`** | **Source Data Protection** | Contains 52 downloaded official PDF university merit lists and rank lists. Deletion barred by Rule 5 ("Do not permanently delete any source data"). |
| **`output/college_master.csv`** | **Active Metadata Dependency** | Loaded by [`lead_acquisition/app.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/lead_acquisition/app.py) for the HTML form autocomplete datalist (`get_college_datalist`). |
| **`output/college_outreach_queue.csv`** | **Active Endpoint Dependency** | Loaded by [`lead_acquisition/app.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/lead_acquisition/app.py) for admin outreach preview (`/admin/outreach/preview`) and dispatch. |
| **Core Master Datasets** | **Academic Baseline** | `academic_records.csv`, `public_academic_records.csv`, `source_inventory.csv`, `official_source_inventory.csv`. |

---

## 4. Test Suite Adaptations & Zero Breakage

Historical regression tests were safely updated with dual-path resolution (`archive/historical_outputs/<folder>` if present, falling back to `output/<folder>`):

1. [`tests/test_undergraduate_v2.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/tests/test_undergraduate_v2.py)
2. [`tests/test_undergraduate_v3.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/tests/test_undergraduate_v3.py)
3. [`tests/test_undergraduate_v4.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/tests/test_undergraduate_v4.py)
4. [`tests/test_undergraduate_v5.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/tests/test_undergraduate_v5.py)
5. [`tests/test_contact_enrichment_v7.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/tests/test_contact_enrichment_v7.py)
6. [`tests/test_contact_enrichment_v8.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/tests/test_contact_enrichment_v8.py)
7. [`tests/test_v10_pipeline.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/tests/test_v10_pipeline.py)
8. [`tests/test_v10_1_audit.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/tests/test_v10_1_audit.py)
9. [`tests/test_v10_2_audit.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/tests/test_v10_2_audit.py)
10. [`tests/test_v10_3_audit.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/tests/test_v10_3_audit.py)
11. [`tests/test_v10_4_audit.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/tests/test_v10_4_audit.py)

### Automated Test Verification:
```
Ran 160 tests in 11.489s
OK
```
Zero test regressions; all historical validations passed cleanly.

---

## 5. Security & Privacy Compliance

- **No Secrets in Archives:** Confirmed that `.env`, API keys, passwords, OTP codes, or SQLite database files (`data/leads.db`) were never placed into `archive/` or any release zip.
- **Git Ignore Protection:** Confirmed `.gitignore` actively ignores `.env`, `*.env`, `data/*.db`, and `*.db`.
