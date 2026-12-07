"""V10.7 Master Pipeline: Multi-Source Bulk Student Lead Acquisition.

Extracts, normalizes, deduplicates, and validates student contact leads across multiple
authorized input sources:
- Permitted files in inputs/ (CSV, Excel .xlsx, SQLite .db)
- Authorized institutional / TPO partner exports
- Voluntary student opt-in registrations from data/leads.db
- Client-provided authorized contact lists

Outputs exactly the required deliverables:
1. output/v10_7/client_leads.csv (Strictly: name,email,mobile_number,college_name,passing_year)
2. output/v10_7/lead_provenance.csv (Full internal audit tracking)
3. output/v10_7/incomplete_records.csv
4. output/v10_7/duplicate_records.csv
5. output/v10_7/quarantined_records.csv
6. output/v10_7/rejected_records.csv
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict

from v10_7_engine.bulk_lead_acquisition import MultiSourceLeadPipeline, CLIENT_COLUMNS
from v10_7_engine.college_partnership_channel import CollegePartnershipChannelEngine
from v10_7_engine.lead_acquisition import LeadAcquisitionEngineV10_7

BASE_DIR = Path(__file__).resolve().parent
INPUTS_DIR = BASE_DIR / "inputs"
OUTPUT_DIR = BASE_DIR / "output" / "v10_7"
CLIENT_LEADS_CSV = OUTPUT_DIR / "client_leads.csv"
REPORT_MD = OUTPUT_DIR / "V10_7_PRODUCTION_READINESS_REPORT.md"


def run_v10_7_pipeline() -> Dict[str, Any]:
    print("=" * 80)
    print("STARTING BCU + BU V10.7 MULTI-SOURCE STUDENT LEAD ACQUISITION PIPELINE")
    print("=" * 80)

    # 1. Execute College-Level Partnership Channel Engine
    print("\n1. Building & Refreshing College Partnership Channel:")
    channel_engine = CollegePartnershipChannelEngine(
        college_master_csv=OUTPUT_DIR.parent / "college_master.csv",
        student_master_csv=BASE_DIR / "clean_bachelors_master.csv",
        output_dir=OUTPUT_DIR
    )
    channel_res = channel_engine.process_and_generate_prospects()
    print(f"  - Total Colleges Processed:                 {channel_res['total_colleges_processed']}")
    print(f"  - Genuinely Verified Direct TPO Channels:   {channel_res['verified_tpo_contacts']}")
    print(f"  - Institutional Contacts Only (Gov DCE/Desk): {channel_res['institutional_contacts_only']}")
    print(f"  - Unverified Affiliated Colleges:           {channel_res['unverified_contacts']}")

    # 2. Discover all input sources for student leads
    pipeline = MultiSourceLeadPipeline(
        inputs_dir=INPUTS_DIR,
        output_dir=OUTPUT_DIR,
        db_path=BASE_DIR / "data" / "leads.db",
        college_master=OUTPUT_DIR.parent / "college_master.csv"
    )

    print("\n2. Discovering available student lead input sources:")
    sources = pipeline.discover_input_sources()
    print(f"  Found {len(sources)} input sources:")
    for s in sources:
        auth_label = "AUTHORIZED" if s["is_authorized"] else "UNVERIFIED_AUTHORIZATION (Quarantine Candidate)"
        print(f"    - [{s['file_type'].upper()}] {s['source_name']} (Type: {s['source_type']} | {auth_label})")

    # 3. Execute bulk processing across all student sources
    print("\n3. Processing records through multi-source ingestion engine:")
    print("  - Mapping 5 core fields: name, email, mobile_number, college_name, passing_year")
    print("  - Normalizing email & validating RFC syntax")
    print("  - Normalizing Indian mobile numbers to 10-digit format")
    print("  - Standardizing college names")
    print("  - Validating explicit passing years (No guessing)")
    print("  - Cross-source de-duplication")
    print("  - Source permission & authorization quarantine checks")

    results = pipeline.process_all_sources()

    print("\n" + "=" * 80)
    print("MULTI-SOURCE INGESTION & PIPELINE EXECUTION RESULTS")
    print("=" * 80)
    print(f"  Total Raw Records Scanned:          {results['total_scanned']}")
    print(f"  Eligible Client Leads Exported:     {results['eligible_client_leads']}")
    print(f"  Newly Delivered Leads:              {results['newly_added_leads']}")
    print(f"  Incomplete Records (Missing Field): {results['incomplete_records']}")
    print(f"  Duplicate Records Suppressed:       {results['duplicate_records']}")
    print(f"  Quarantined Records (Unauthorized): {results['quarantined_records']}")
    print(f"  Rejected Records (Test/Opt-Out):    {results['rejected_records']}")
    print(f"  Provenance Audit Rows Recorded:     {results['provenance_tracked']}")

    print("\nSource-Level Breakdown:")
    for sm in results["source_summary"]:
        print(f"  - {sm['source_name']} ({sm['source_type']}):")
        print(f"      Total: {sm['total_records']} | Eligible: {sm['eligible']} | Incomplete: {sm['incomplete']} | Quarantined: {sm['quarantined']} | Duplicate: {sm['duplicate']} | Rejected: {sm['rejected']}")

    print("\nDeliverable Files Generated:")
    print(f"  1. College Prospects CSV:    {channel_engine.prospects_csv}")
    print(f"  2. Conversation Tracker CSV: {channel_engine.tracker_csv}")
    print(f"  3. Outreach Templates MD:    {channel_engine.templates_md}")
    print(f"  4. Client Leads CSV:         {pipeline.client_leads_csv}")
    print(f"  5. Lead Provenance CSV:      {pipeline.lead_provenance_csv}")
    print(f"  6. Incomplete CSV:           {pipeline.incomplete_records_csv}")
    print(f"  7. Duplicate CSV:            {pipeline.duplicate_records_csv}")
    print(f"  8. Quarantined CSV:          {pipeline.quarantined_records_csv}")
    print(f"  9. Rejected CSV:             {pipeline.rejected_records_csv}")

    # Write summary audit report
    report_content = f"""# V10.7 Multi-Source Lead Acquisition Pipeline Execution Report

**Execution Timestamp:** {pipeline.client_leads_csv.stat().st_mtime if pipeline.client_leads_csv.exists() else 'N/A'}  
**Target Course:** Online MBA Programme (~₹2,00,000)  
**Primary Deliverable:** `output/v10_7/client_leads.csv`  
**Schema:** `name,email,mobile_number,college_name,passing_year`

---

## 1. Executive Summary & Delivery Figures

| Metric | Count | Governance / Qualification Basis |
| :--- | :---: | :--- |
| **Total Raw Records Scanned** | **{results['total_scanned']}** | Across all discovered files in `inputs/` and `data/leads.db`. |
| **Eligible Delivered Client Leads** | **{results['eligible_client_leads']}** | Meets all 5 fields, authorized source, valid format, de-duplicated. |
| **Newly Delivered Leads (This Run)** | **{results['newly_added_leads']}** | Incremental leads added to deliverable. |
| **Incomplete Records** | **{results['incomplete_records']}** | Missing at least one of the 5 required fields. |
| **Duplicate Records** | **{results['duplicate_records']}** | Repeated mobile numbers or emails suppressed. |
| **Quarantined Records** | **{results['quarantined_records']}** | Source authorization or redistribution rights unestablished. |
| **Rejected Records** | **{results['rejected_records']}** | Test fixtures, synthetic records, or opted-out entries. |
| **Total Provenance Rows Recorded** | **{results['provenance_tracked']}** | Fully traceable in `output/v10_7/lead_provenance.csv`. |

---

## 2. College Partnership Channel Infrastructure

| Institutional Metric | Count | Operational Definition |
| :--- | :---: | :--- |
| **Total Colleges Analyzed** | **{channel_res['total_colleges_processed']}** | Official directory records across BU (294) and BCU (190). |
| **Genuinely Verified Direct TPO Channels** | **{channel_res['verified_tpo_contacts']}** | Confirmed placement officer contacts on official institutional domains. |
| **Institutional Contacts Only (Gov DCE / Admin)** | **{channel_res['institutional_contacts_only']}** | General Principal / Office desks (34 DCE Karnataka + 3 general desks). |
| **Unverified Affiliated Colleges** | **{channel_res['unverified_contacts']}** | Private affiliated institutions using heuristic directory slugs pending live verification. |

---

## 3. Deliverables Manifest

### A. College Partnership Acquisition Channel
1. **[`output/v10_7/college_partnership_prospects.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10_7/college_partnership_prospects.csv)**:
   - All 484 colleges categorized, scored, and prioritized with verified TPO / institutional contacts, enrollments, and source URLs.
2. **[`output/v10_7/partnership_conversation_tracker.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10_7/partnership_conversation_tracker.csv)**:
   - Complete conversation pipeline tracker for operator outreach, MoU tracking, and expected vs received records.
3. **[`output/v10_7/college_outreach_templates.md`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10_7/college_outreach_templates.md)**:
   - 4 tailored, professional outreach proposals for TPOs, Placement Heads, Principals, and Career Services.

### B. Student Lead Acquisition & Client Delivery
4. **[`output/v10_7/client_leads.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10_7/client_leads.csv)**:
   - Exactly 5 columns: `name,email,mobile_number,college_name,passing_year`
5. **[`output/v10_7/lead_provenance.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10_7/lead_provenance.csv)**:
   - Full internal audit tracking across all scanned sources.
6. **[`output/v10_7/incomplete_records.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10_7/incomplete_records.csv)**
7. **[`output/v10_7/duplicate_records.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10_7/duplicate_records.csv)**
8. **[`output/v10_7/quarantined_records.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10_7/quarantined_records.csv)**
9. **[`output/v10_7/rejected_records.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10_7/rejected_records.csv)**
"""
    REPORT_MD.parent.mkdir(parents=True, exist_ok=True)
    with open(REPORT_MD, "w", encoding="utf-8") as f:
        f.write(report_content)

    print("=" * 80)
    print("V10.7 MULTI-SOURCE PIPELINE EXECUTION COMPLETE")
    print("=" * 80)

    return results


if __name__ == "__main__":
    run_v10_7_pipeline()
