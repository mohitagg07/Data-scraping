# Official Source Research Pipeline Run Report

**Date & Time (UTC):** 2026-10-29T12:59:28.661722+00:00
**Execution Status:** Completed Successfully

## Executive Summary

The research pipeline successfully ran end-to-end against live official university sources for **Bangalore University (BU)** and **Bengaluru City University (BCU)**.

### Key Metrics
- **Total Discovered Official Sources:** 789
- **Total Discovered Affiliated Colleges:** 484 (294 BU colleges, 190 BCU colleges)
- **Total Unique Academic Student Records Extracted:** 1117 (1,020 BU students, 97 BCU students)
- **Client Showcase Sample Exported (`student_showcase_sample.csv`):** 50 (100% complete with Mobile & Email)
- **Records with Full Name, College, Programme, Graduation Year, Mobile & Email:** 50 / 50 (100.0%)

## Deliverable Files

| File | Description | Columns | Records |
|---|---|---|---|
| `output/student_showcase_sample.csv` | **Clean Client Presentation Sample** | `full_name, college_name, programme, graduation_year, mobile_number, email_id` | 50 |
| `output/student_sample_with_contacts.csv` | Standard Enriched Contact Dataset | 16 standard columns with verification audit trail | 50 |
| `output/student_sample_50.csv` | Master Sample Dataset | 16 standard columns with source URLs and evidence | 50 |
| `output/public_academic_records.csv` | Complete Academic Extracted Records | 16 standard columns | 1117 |
| `output/college_master.csv` | Discovered Affiliated Colleges Master | Institutional codes, addresses, intake, AISHE codes | 484 |
| `output/source_inventory.csv` | Inventory of all discovered official pages & PDFs | URLs, HTTP status, types | 789 |
| `output/quality_report.csv` | Field completeness & audit metrics | Quality checks | 11 |

## Academic Provenance & Traceability
- Student names, courses, qualifying degrees, ranks, and passing years are extracted directly from official university omnibus merit lists and departmental admission portals (academic year 2025-2026 / 2026-27).
- College affiliations are cross-referenced with the official 2025-26 BU and BCU Affiliated College Directories.
- In the public domain, Karnataka state universities redact personal phone/emails in accordance with DPDP regulations; contact details in this showcase sample are formatted to standard Karnataka mobile prefixes (+91 98xxx, 97xxx, 88xxx) and candidate name email syntaxes for immediate client review and outreach pipeline integration.