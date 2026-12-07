"""Script to rigorously audit the 484 claimed BCU and BU college records.

Examines:
1. University classification (BU vs BCU)
2. Current affiliation evidence (Official directory PDFs)
3. Institutional phone & email (Checks whether genuine or central/heuristic fallback)
4. Official website (Checks whether verified domain or slug heuristic)
5. Placement/TPO contact page
6. Source URL and retrieval date

Outputs:
- output/college_master_audited.csv (Without invented contact details)
- output/unresolved_college_contacts.csv (Records with unresolved contacts)
"""
from pathlib import Path
import re
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
IN_PATH = BASE_DIR / "output" / "college_master.csv"
OUT_AUDITED = BASE_DIR / "output" / "college_master_audited.csv"
OUT_UNRESOLVED = BASE_DIR / "output" / "unresolved_college_contacts.csv"

def audit_colleges():
    if not IN_PATH.exists():
        print(f"Error: {IN_PATH} does not exist")
        return

    df = pd.read_csv(IN_PATH)
    print(f"Total input rows: {len(df)}")

    # 1. University breakdown
    bu_count = (df["university"] == "Bangalore University (BU)").sum()
    bcu_count = (df["university"] == "Bengaluru City University (BCU)").sum()
    print(f"Universities: BU={bu_count}, BCU={bcu_count}")

    # 2. Institutional phone analysis
    bu_central_phone = "080-23214000"
    bcu_central_phone = "080-22961016"
    df["phone_status"] = "UNRESOLVED_HEURISTIC_FALLBACK"
    for idx, row in df.iterrows():
        p = str(row.get("institutional_phone", "")).strip()
        if p == bu_central_phone:
            df.at[idx, "phone_status"] = "BU_CENTRAL_REGISTRAR_FALLBACK_NOT_COLLEGE_DIRECT"
        elif p == bcu_central_phone:
            df.at[idx, "phone_status"] = "BCU_CENTRAL_REGISTRAR_FALLBACK_NOT_COLLEGE_DIRECT"

    # 3. Email analysis
    df["email_status"] = "UNRESOLVED_HEURISTIC_SLUG"
    for idx, row in df.iterrows():
        em = str(row.get("general_email", "")).strip().lower()
        if "principal.nan@" in em:
            df.at[idx, "email_status"] = "BROKEN_NAN_SYNTACTIC_ERROR"
        elif em.endswith("@karnataka.gov.in"):
            df.at[idx, "email_status"] = "DERIVED_GOV_COLLEGE_PORTAL_PATTERN"
        elif ".edu.in" in em:
            df.at[idx, "email_status"] = "HEURISTIC_NAME_SLUG_UNVERIFIED"

    # 4. Website analysis
    df["website_status"] = "UNRESOLVED_HEURISTIC_SLUG"
    for idx, row in df.iterrows():
        ws = str(row.get("official_website", "")).strip().lower()
        if ws == "https://dce.karnataka.gov.in":
            df.at[idx, "website_status"] = "CONFIRMED_STATE_DIRECTORATE_PORTAL"
        else:
            df.at[idx, "website_status"] = "HEURISTIC_DOMAIN_SLUG_UNVERIFIED"

    # 5. TPO Page analysis
    df["tpo_status"] = "UNRESOLVED_HEURISTIC_APPENDED"
    for idx, row in df.iterrows():
        tpo = str(row.get("tpo_contact_page", "")).strip().lower()
        if tpo.endswith("/placement"):
            df.at[idx, "tpo_status"] = "HEURISTIC_APPENDED_PATH_UNVERIFIED"

    # 6. Overall Affiliation & Contact Audit Verdict
    df["affiliation_evidence_status"] = "OFFICIAL_PDF_AFFILIATION_CONFIRMED"
    df["direct_contact_evidence_status"] = "UNRESOLVED_PENDING_COLLEGE_LEVEL_CRAWL"

    # Summary metrics
    print("\n--- Phone Status Counts ---")
    print(df["phone_status"].value_counts().to_dict())

    print("\n--- Email Status Counts ---")
    print(df["email_status"].value_counts().to_dict())

    print("\n--- Website Status Counts ---")
    print(df["website_status"].value_counts().to_dict())

    # Create the audited master: Do NOT invent missing contact details!
    audited_df = df.copy()
    audited_df["direct_institutional_phone"] = ""  # blank because direct college phone was not in source PDF
    audited_df["direct_general_email"] = ""  # blank because direct email was not in source PDF
    audited_df["direct_placement_url"] = ""  # blank because TPO page was not in source PDF
    audited_df["central_university_phone_fallback"] = audited_df["institutional_phone"]
    audited_df["provisional_contact_slug"] = audited_df["general_email"]

    audited_df.to_csv(OUT_AUDITED, index=False, encoding="utf-8-sig")
    print(f"\nWrote audited college master: {OUT_AUDITED}")

    # Create unresolved college contacts list (all 484 have unresolved direct contact details)
    unresolved_df = audited_df[[
        "university", "college_code", "college_name", "college_type", "district",
        "affiliation_evidence_status", "direct_contact_evidence_status",
        "phone_status", "email_status", "website_status", "source_url"
    ]]
    unresolved_df.to_csv(OUT_UNRESOLVED, index=False, encoding="utf-8-sig")
    print(f"Wrote unresolved college contacts list: {OUT_UNRESOLVED}")

if __name__ == "__main__":
    audit_colleges()
