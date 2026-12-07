import os
import re
from collections import defaultdict, Counter
import pandas as pd

FILE_NORTH_MASTER = r"C:\Users\mohit\Downloads\without contact bang north university 2026.xlsx"
FILE_CENTRAL_MASTER = r"C:\Users\mohit\Downloads\without contact bang central degree 2026.xlsx"
FILE_NORTH_SAMPLE = r"C:\Users\mohit\Downloads\sample  Bang North university  2026.xlsx"
FILE_CENTRAL_SAMPLE = r"C:\Users\mohit\Downloads\sample bang central university 2026.xlsx"

OUTPUT_DIR = r"c:\Users\mohit\Desktop\BCU_BU_Research_Scraper\output"
ROOT_DIR = r"c:\Users\mohit\Desktop\BCU_BU_Research_Scraper"

def normalize_text(val):
    if pd.isna(val):
        return ""
    s = str(val).strip().lower()
    s = re.sub(r"\s+", " ", s)
    return s

def normalize_email_str(val):
    if pd.isna(val):
        return ""
    s = str(val).strip().lower()
    return s

def normalize_phone_str(val):
    if pd.isna(val):
        return ""
    digits = re.sub(r"\D+", "", str(val))
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    return digits

def validate_email_syntax(email):
    if not email:
        return False
    # RFC 5322 simplified regex for email syntax
    pat = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)+$"
    return bool(re.match(pat, email))

# Role-based prefixes
ROLE_BASED_PREFIXES = [
    r"^info[0-9]*@",
    r"^admin[0-9]*@",
    r"^administrator[0-9]*@",
    r"^college[0-9]*@",
    r"^principal[0-9]*@",
    r"^contact[0-9]*@",
    r"^contactus[0-9]*@",
    r"^admission[s]?[0-9]*@",
    r"^office[0-9]*@",
    r"^support[0-9]*@",
    r"^help[0-9]*@",
    r"^helpdesk[0-9]*@",
    r"^enquiry[0-9]*@",
    r"^inquiry[0-9]*@",
    r"^mail[0-9]*@",
    r"^eveningcollege[0-9]*@",
    r"^placement[s]?[0-9]*@",
    r"^exam[s]?[0-9]*@",
    r"^test[0-9]*@",
    r"^library[0-9]*@",
    r"^accounts[0-9]*@",
    r"^academic[s]?[0-9]*@"
]

SUSPICIOUS_DOMAINS = {
    "gamil.com", "gmai.com", "gmial.com", "gmil.com", "gmaill.com", "gmal.com",
    "yaho.com", "yahooo.com", "yahoogroups.com", "outlok.com", "hotmial.com",
    "hotmale.com", "redifmail.com", "rediffmial.com", "gnail.com", "gmaik.com"
}

def is_role_based_email(email):
    if not email or "@" not in email:
        return False
    for pat in ROLE_BASED_PREFIXES:
        if re.search(pat, email):
            return True
    local_part, domain = email.split("@", 1)
    # Check if local part explicitly contains role words
    if any(k in local_part for k in ["degreecollege", "eveningcollege", "millatschool", "principal"]):
        return True
    return False

def is_suspicious_domain(email):
    if not email or "@" not in email:
        return False
    parts = email.split("@", 1)
    if len(parts) == 2:
        dom = parts[1].strip().lower()
        if dom in SUSPICIOUS_DOMAINS:
            return True
    return False

print("1. Loading datasets...")
df_north_master = pd.read_excel(FILE_NORTH_MASTER)
df_central_master = pd.read_excel(FILE_CENTRAL_MASTER)

# In sample files, row 0 is data
df_north_sample = pd.read_excel(FILE_NORTH_SAMPLE, header=None)
df_central_sample = pd.read_excel(FILE_CENTRAL_SAMPLE, header=None)

print(f"North Master: {len(df_north_master)} | Central Master: {len(df_central_master)}")
print(f"North Sample: {len(df_north_sample)} | Central Sample: {len(df_central_sample)}")

# Prepare Sample Lookups: (norm_name, norm_email, norm_college, norm_prog) -> phone
north_sample_lookup = {}
for idx, r in df_north_sample.iterrows():
    c = normalize_text(r[0])
    n = normalize_text(r[1])
    p = normalize_phone_str(r[2])
    e = normalize_email_str(r[3])
    pr = normalize_text(r[4])
    k4 = (n, e, c, pr)
    north_sample_lookup[k4] = p

central_sample_lookup = {}
for idx, r in df_central_sample.iterrows():
    c = normalize_text(r[0])
    n = normalize_text(r[1])
    p = normalize_phone_str(r[2])
    e = normalize_email_str(r[3])
    pr = normalize_text(r[4])
    k4 = (n, e, c, pr)
    central_sample_lookup[k4] = p

print(f"North sample lookup entries: {len(north_sample_lookup)}")
print(f"Central sample lookup entries: {len(central_sample_lookup)}")

# Process North Master
records = []

# First pass: collect all email occurrences across entire master dataset (and university level)
email_to_records = defaultdict(list)

# North records processing
for idx, r in df_north_master.iterrows():
    col_name = str(r.get("College Name", "") if pd.notna(r.get("College Name")) else "")
    st_name = str(r.get("Student Name", "") if pd.notna(r.get("Student Name")) else "")
    raw_email = str(r.get("Student Email ID", "") if pd.notna(r.get("Student Email ID")) else "")
    prog = str(r.get("Program(s)", "") if pd.notna(r.get("Program(s)")) else "")
    
    norm_c = normalize_text(col_name)
    norm_n = normalize_text(st_name)
    norm_e = normalize_email_str(raw_email)
    norm_p = normalize_text(prog)
    
    k4 = (norm_n, norm_e, norm_c, norm_p)
    matched_phone = north_sample_lookup.get(k4, "")
    
    rec = {
        "record_id": f"BNU-{idx+1:05d}",
        "university": "Bengaluru North University",
        "college_name": col_name,
        "student_name": st_name,
        "program": prog,
        "original_email": raw_email,
        "normalized_email": norm_e,
        "norm_name": norm_n,
        "norm_college": norm_c,
        "norm_program": norm_p,
        "sample_mobile_number": matched_phone,
        "mobile_match_status": "EXACT_SAMPLE_MATCH" if matched_phone else "NO_MOBILE_IN_MASTER",
        "passing_year": "" # Strictly not inferred
    }
    records.append(rec)
    if norm_e:
        email_to_records[norm_e].append(rec)

# Central records processing
for idx, r in df_central_master.iterrows():
    col_name = str(r.get("College Name", "") if pd.notna(r.get("College Name")) else "")
    st_name = str(r.get("Student Name", "") if pd.notna(r.get("Student Name")) else "")
    raw_email = str(r.get("Student Email ID", "") if pd.notna(r.get("Student Email ID")) else "")
    prog = str(r.get("Program(s)", "") if pd.notna(r.get("Program(s)")) else "")
    
    norm_c = normalize_text(col_name)
    norm_n = normalize_text(st_name)
    norm_e = normalize_email_str(raw_email)
    norm_p = normalize_text(prog)
    
    k4 = (norm_n, norm_e, norm_c, norm_p)
    matched_phone = central_sample_lookup.get(k4, "")
    
    rec = {
        "record_id": f"BCU-{idx+1:05d}",
        "university": "Bengaluru Central University",
        "college_name": col_name,
        "student_name": st_name,
        "program": prog,
        "original_email": raw_email,
        "normalized_email": norm_e,
        "norm_name": norm_n,
        "norm_college": norm_c,
        "norm_program": norm_p,
        "sample_mobile_number": matched_phone,
        "mobile_match_status": "EXACT_SAMPLE_MATCH" if matched_phone else "NO_MOBILE_IN_MASTER",
        "passing_year": "" # Strictly not inferred
    }
    records.append(rec)
    if norm_e:
        email_to_records[norm_e].append(rec)

print(f"Total processed master records: {len(records)}")
assert len(records) == 55713, f"Expected 55713, got {len(records)}"

# Second pass: classify email status and build shared email review
shared_email_list = []
classification_counts = Counter()

for rec in records:
    em = rec["normalized_email"]
    if not em:
        rec["email_syntax_valid"] = False
        rec["email_classification"] = "MISSING_EMAIL"
        rec["shared_student_count"] = 0
        rec["email_quality_notes"] = "Email address missing in source row"
        classification_counts["MISSING_EMAIL"] += 1
        continue
        
    syntax_ok = validate_email_syntax(em)
    rec["email_syntax_valid"] = syntax_ok
    shared_cnt = len(email_to_records[em])
    rec["shared_student_count"] = shared_cnt
    
    is_susp = is_suspicious_domain(em)
    is_role = is_role_based_email(em)
    
    # Priority for classification:
    # 1. Invalid Syntax
    # 2. Suspicious Domain (e.g. gamil.com)
    # 3. Generic / Role-based
    # 4. Shared (shared_cnt > 1)
    # 5. Unique Personal
    
    if not syntax_ok:
        rec["email_classification"] = "INVALID_SYNTAX"
        rec["email_quality_notes"] = "Malformed email syntax"
    elif is_susp:
        rec["email_classification"] = "SUSPICIOUS_DOMAIN"
        rec["email_quality_notes"] = f"Suspicious domain ({em.split('@')[1]}); suspected typo not auto-corrected"
    elif is_role:
        rec["email_classification"] = "GENERIC_ROLE_BASED"
        rec["email_quality_notes"] = "Generic or administrative role-based email prefix"
    elif shared_cnt > 1:
        rec["email_classification"] = "SHARED_MULTI_STUDENT"
        rec["email_quality_notes"] = f"Shared across {shared_cnt} student records"
    else:
        rec["email_classification"] = "UNIQUE_PERSONAL"
        rec["email_quality_notes"] = "Unique format, unverified ownership"
        
    classification_counts[rec["email_classification"]] += 1

# Build shared email review data
# "For every repeated email, report: Email address, Number of student records using it, Associated student names, Associated colleges, University"
shared_emails_processed = set()
for em, rec_list in email_to_records.items():
    if len(rec_list) > 1:
        # Sort by count desc
        names = list(dict.fromkeys([r["student_name"] for r in rec_list]))
        colleges = list(dict.fromkeys([r["college_name"] for r in rec_list]))
        unis = list(dict.fromkeys([r["university"] for r in rec_list]))
        
        shared_email_list.append({
            "email_address": em,
            "student_record_count": len(rec_list),
            "university": "; ".join(unis),
            "associated_colleges_count": len(colleges),
            "associated_colleges": "; ".join(colleges[:10]) + (f" ... (+{len(colleges)-10} more)" if len(colleges) > 10 else ""),
            "associated_student_names_count": len(names),
            "sample_student_names": "; ".join(names[:10]) + (f" ... (+{len(names)-10} more)" if len(names) > 10 else ""),
            "is_suspicious_domain": is_suspicious_domain(em),
            "is_role_based": is_role_based_email(em),
            "has_sample_mobile": any(bool(r["sample_mobile_number"]) for r in rec_list)
        })

shared_email_list.sort(key=lambda x: x["student_record_count"], reverse=True)

print("\n" + "=" * 80)
print("EMAIL CLASSIFICATION BREAKDOWN (N = 55,713)")
print("=" * 80)
for k, v in classification_counts.most_common():
    print(f"  {k}: {v} ({v/len(records)*100:.2f}%)")

print(f"\nUnique Normalized Email Addresses: {len(email_to_records)}")
print(f"Distinct Shared Email Addresses (used by >1 record): {len(shared_email_list)}")

# Mobile matches
matched_mobiles = [r for r in records if r["sample_mobile_number"]]
print(f"\nTotal Exact Sample Mobile Matches in Master: {len(matched_mobiles)} / 182")
bnu_mobiles = [r for r in matched_mobiles if r["university"] == "Bengaluru North University"]
bcu_mobiles = [r for r in matched_mobiles if r["university"] == "Bengaluru Central University"]
print(f"  BNU Matched Mobiles: {len(bnu_mobiles)} / 78")
print(f"  BCU Matched Mobiles: {len(bcu_mobiles)} / 104")

# Export clean_bachelors_master.csv
# Columns: record_id, university, college_name, student_name, program, original_email, normalized_email, email_syntax_valid, email_classification, shared_student_count, sample_mobile_number, mobile_match_status, passing_year, email_quality_notes
df_clean = pd.DataFrame(records)
drop_cols = ["norm_name", "norm_college", "norm_program"]
df_clean = df_clean.drop(columns=drop_cols)

# Output paths
clean_master_out = os.path.join(OUTPUT_DIR, "clean_bachelors_master.csv")
clean_master_root = os.path.join(ROOT_DIR, "clean_bachelors_master.csv")

shared_review_out = os.path.join(OUTPUT_DIR, "shared_email_review.csv")
shared_review_root = os.path.join(ROOT_DIR, "shared_email_review.csv")

df_clean.to_csv(clean_master_out, index=False, encoding="utf-8-sig")
df_clean.to_csv(clean_master_root, index=False, encoding="utf-8-sig")
print(f"\nSaved {clean_master_out} and {clean_master_root} ({len(df_clean)} rows)")

df_shared = pd.DataFrame(shared_email_list)
df_shared.to_csv(shared_review_out, index=False, encoding="utf-8-sig")
df_shared.to_csv(shared_review_root, index=False, encoding="utf-8-sig")
print(f"Saved {shared_review_out} and {shared_review_root} ({len(df_shared)} rows)")

print("\nProcessing complete!")
