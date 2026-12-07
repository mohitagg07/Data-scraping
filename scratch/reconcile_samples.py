import os
import re
from collections import defaultdict, Counter
import pandas as pd

# Paths to the 4 Excel files
FILE_NORTH_SAMPLE = r"C:\Users\mohit\Downloads\sample  Bang North university  2026.xlsx"
FILE_NORTH_MASTER = r"C:\Users\mohit\Downloads\without contact bang north university 2026.xlsx"
FILE_CENTRAL_SAMPLE = r"C:\Users\mohit\Downloads\sample bang central university 2026.xlsx"
FILE_CENTRAL_MASTER = r"C:\Users\mohit\Downloads\without contact bang central degree 2026.xlsx"

def normalize_text(val):
    if pd.isna(val):
        return ""
    s = str(val).strip().lower()
    # Normalize multiple whitespace
    s = re.sub(r"\s+", " ", s)
    return s

def normalize_email(val):
    if pd.isna(val):
        return ""
    s = str(val).strip().lower()
    return s

def normalize_phone(val):
    if pd.isna(val):
        return ""
    # Extract digits
    digits = re.sub(r"\D+", "", str(val))
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    return digits

def load_sample_file(path):
    # The first row is actually a data row, not header
    df_raw = pd.read_excel(path, header=None)
    # Check if first row looks like headers or data
    # In both samples: Col 0: College, Col 1: Name, Col 2: Phone, Col 3: Email, Col 4: Programme
    df = df_raw.rename(columns={
        0: "college_name",
        1: "student_name",
        2: "mobile_number",
        3: "student_email",
        4: "program"
    })
    return df

def load_master_file(path):
    df = pd.read_excel(path)
    # Columns in master: ['College Name', 'Student Name', 'Unnamed: 2', 'Student Email ID', 'Program(s)']
    df = df.rename(columns={
        "College Name": "college_name",
        "Student Name": "student_name",
        "Student Email ID": "student_email",
        "Program(s)": "program"
    })
    return df

print("Loading datasets...")
df_north_sample = load_sample_file(FILE_NORTH_SAMPLE)
df_north_master = load_master_file(FILE_NORTH_MASTER)
df_central_sample = load_sample_file(FILE_CENTRAL_SAMPLE)
df_central_master = load_master_file(FILE_CENTRAL_MASTER)

print(f"North Sample rows: {len(df_north_sample)} | North Master rows: {len(df_north_master)}")
print(f"Central Sample rows: {len(df_central_sample)} | Central Master rows: {len(df_central_master)}")

def analyze_university(name, df_sample, df_master):
    print("\n" + "=" * 80)
    print(f"ANALYSIS FOR: {name}")
    print("=" * 80)
    
    # Clean and normalize sample
    sample_records = []
    for idx, r in df_sample.iterrows():
        rec = {
            "orig_college": str(r.get("college_name", "")),
            "orig_name": str(r.get("student_name", "")),
            "orig_mobile": str(r.get("mobile_number", "")),
            "orig_email": str(r.get("student_email", "")),
            "orig_program": str(r.get("program", "")),
            "norm_college": normalize_text(r.get("college_name")),
            "norm_name": normalize_text(r.get("student_name")),
            "norm_mobile": normalize_phone(r.get("mobile_number")),
            "norm_email": normalize_email(r.get("student_email")),
            "norm_program": normalize_text(r.get("program")),
            "sample_row": idx + 1
        }
        sample_records.append(rec)
        
    # Clean and normalize master
    master_records = []
    # Build master lookups
    master_4way = defaultdict(list)
    master_name_email = defaultdict(list)
    master_name_only = defaultdict(list)
    master_email_only = defaultdict(list)
    
    for idx, r in df_master.iterrows():
        mrec = {
            "college_name": str(r.get("college_name", "")),
            "student_name": str(r.get("student_name", "")),
            "student_email": str(r.get("student_email", "")),
            "program": str(r.get("program", "")),
            "norm_college": normalize_text(r.get("college_name")),
            "norm_name": normalize_text(r.get("student_name")),
            "norm_email": normalize_email(r.get("student_email")),
            "norm_program": normalize_text(r.get("program")),
            "master_row": idx + 2 # Excel 1-indexed header + 1
        }
        master_records.append(mrec)
        
        k4 = (mrec["norm_name"], mrec["norm_email"], mrec["norm_college"], mrec["norm_program"])
        master_4way[k4].append(mrec)
        
        kne = (mrec["norm_name"], mrec["norm_email"])
        master_name_email[kne].append(mrec)
        
        kn = mrec["norm_name"]
        master_name_only[kn].append(mrec)
        
        ke = mrec["norm_email"]
        master_email_only[ke].append(mrec)

    # 1. Reconciliation & Match counts
    exact_4way_matches = []
    exact_name_email_matches = []
    name_only_matches = []
    email_only_matches = []
    unmatched_samples = []
    
    for s in sample_records:
        k4 = (s["norm_name"], s["norm_email"], s["norm_college"], s["norm_program"])
        kne = (s["norm_name"], s["norm_email"])
        kn = s["norm_name"]
        ke = s["norm_email"]
        
        m4 = master_4way.get(k4, [])
        mne = master_name_email.get(kne, [])
        mn = master_name_only.get(kn, [])
        me = master_email_only.get(ke, [])
        
        s["matches_4way"] = m4
        s["matches_name_email"] = mne
        s["matches_name_only"] = mn
        s["matches_email_only"] = me
        
        if m4:
            exact_4way_matches.append(s)
        elif mne:
            exact_name_email_matches.append(s)
        elif mn or me:
            name_only_matches.append(s)
        else:
            unmatched_samples.append(s)

    print(f"Total Sample Records: {len(sample_records)}")
    print(f"Total Master Records: {len(master_records)}")
    print(f"Exact 4-Way Matches (Name + Email + College + Programme): {len(exact_4way_matches)} ({len(exact_4way_matches)/len(sample_records)*100:.1f}%)")
    print(f"Exact Name + Email Matches (Different College/Prog string): {len(exact_name_email_matches)}")
    print(f"Partial Matches (Name only or Email only): {len(name_only_matches)}")
    print(f"Completely Unmatched in Master: {len(unmatched_samples)}")

    # 2. Unique phones and emails in sample
    phones = [s["norm_mobile"] for s in sample_records if s["norm_mobile"]]
    emails = [s["norm_email"] for s in sample_records if s["norm_email"]]
    names = [s["norm_name"] for s in sample_records if s["norm_name"]]
    
    print(f"\nContact Uniqueness in Sample:")
    print(f"  Valid Mobile Digits (10-digit): {len([p for p in phones if len(p) == 10])} / {len(phones)}")
    print(f"  Unique Mobile Numbers: {len(set(phones))}")
    print(f"  Unique Email Addresses: {len(set(emails))}")
    print(f"  Unique Student Names: {len(set(names))}")

    # 3. Duplicate mobile numbers
    phone_counts = Counter(phones)
    dup_phones = {p: c for p, c in phone_counts.items() if c > 1}
    print(f"  Duplicate Mobile Numbers: {len(dup_phones)}")
    for p, c in dup_phones.items():
        matched_names = [s["orig_name"] for s in sample_records if s["norm_mobile"] == p]
        print(f"    Phone {p}: {c} times -> Names: {matched_names}")

    # 4. Duplicate student names
    name_counts = Counter(names)
    dup_names = {n: c for n, c in name_counts.items() if c > 1}
    print(f"  Duplicate Student Names: {len(dup_names)}")
    for n, c in list(dup_names.items())[:5]:
        print(f"    Name '{n}': {c} times")

    # 5. Shared emails across multiple student names
    email_to_names = defaultdict(set)
    for s in sample_records:
        if s["norm_email"]:
            email_to_names[s["norm_email"]].add(s["orig_name"])
            
    shared_emails = {e: n for e, n in email_to_names.items() if len(n) > 1}
    print(f"\nEmails Shared by Multiple Student Names: {len(shared_emails)}")
    for e, nms in shared_emails.items():
        print(f"    Email: {e} -> Shared by {len(nms)} students: {list(nms)}")

    # 6. Invalid or typo-like email domains
    common_typos = {"gamil.com", "gmai.com", "gmial.com", "gmil.com", "gmaill.com", "yaho.com", "yahooo.com", "outlok.com", "hotmial.com"}
    typo_emails = []
    invalid_syntax_emails = []
    for s in sample_records:
        em = s["norm_email"]
        if "@" in em:
            domain = em.split("@", 1)[1]
            if domain in common_typos:
                typo_emails.append((em, domain, s["orig_name"]))
            if not re.match(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$", em):
                invalid_syntax_emails.append((em, s["orig_name"]))
        elif em:
            invalid_syntax_emails.append((em, s["orig_name"]))
            
    print(f"\nTypo-like Email Domains: {len(typo_emails)}")
    for em, dom, nm in typo_emails:
        print(f"    Typo Domain: {em} ({dom}) for {nm}")
        
    print(f"Invalid Syntax Emails: {len(invalid_syntax_emails)}")
    for em, nm in invalid_syntax_emails:
        print(f"    Invalid Syntax: {em} for {nm}")

    # 7. Passing Year Check
    print(f"\nPassing Year Availability:")
    print(f"  Explicit passing_year column in Sample: None (Columns are: College, Name, Mobile, Email, Programme)")
    print(f"  Explicit passing_year column in Master: None (Columns are: College Name, Student Name, Unnamed: 2, Student Email ID, Program(s))")
    print(f"  Filename mentions: 2026")
    print(f"  Field status: NOT PROVIDED IN DATA ROWS. Missing passing year must NOT be inferred.")

    return {
        "sample_records": sample_records,
        "master_records": master_records,
        "exact_4way_matches": exact_4way_matches,
        "exact_name_email_matches": exact_name_email_matches,
        "unique_phones": len(set(phones)),
        "unique_emails": len(set(emails)),
        "unique_names": len(set(names)),
        "dup_phones": dup_phones,
        "shared_emails": shared_emails,
        "typo_emails": typo_emails,
        "invalid_syntax_emails": invalid_syntax_emails
    }

res_north = analyze_university("Bengaluru North University (BNU)", df_north_sample, df_north_master)
res_central = analyze_university("Bengaluru Central University (BCU)", df_central_sample, df_central_master)

print("\n" + "=" * 80)
print("PREVIEW OF 5 MATCHED RECORDS FROM EACH SAMPLE")
print("=" * 80)
print("North Sample 5-Column Preview (name, email, mobile_number, college_name, passing_year):")
for r in res_north["exact_4way_matches"][:5]:
    print(f"  Name: {r['orig_name']} | Email: {r['orig_email']} | Mobile: {r['norm_mobile']} | College: {r['orig_college']} | Passing Year: [UNSPECIFIED_IN_ROW]")

print("\nCentral Sample 5-Column Preview (name, email, mobile_number, college_name, passing_year):")
for r in res_central["exact_4way_matches"][:5]:
    print(f"  Name: {r['orig_name']} | Email: {r['orig_email']} | Mobile: {r['norm_mobile']} | College: {r['orig_college']} | Passing Year: [UNSPECIFIED_IN_ROW]")
