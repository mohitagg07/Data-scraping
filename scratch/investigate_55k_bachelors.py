import os
import re
from collections import defaultdict, Counter
import pandas as pd

FILE_NORTH_MASTER = r"C:\Users\mohit\Downloads\without contact bang north university 2026.xlsx"
FILE_CENTRAL_MASTER = r"C:\Users\mohit\Downloads\without contact bang central degree 2026.xlsx"

FILE_NORTH_SAMPLE = r"C:\Users\mohit\Downloads\sample  Bang North university  2026.xlsx"
FILE_CENTRAL_SAMPLE = r"C:\Users\mohit\Downloads\sample bang central university 2026.xlsx"

print("=" * 80)
print("1. LOADING MASTER DATASETS (55,713 RECORDS)")
print("=" * 80)

df_north = pd.read_excel(FILE_NORTH_MASTER)
df_central = pd.read_excel(FILE_CENTRAL_MASTER)

print(f"North Master Raw Rows: {len(df_north)}")
print(f"Central Master Raw Rows: {len(df_central)}")
print(f"Total Master Rows: {len(df_north) + len(df_central)}")

print("\nNorth Master Columns:", df_north.columns.tolist())
print("Central Master Columns:", df_central.columns.tolist())

# Rename standard columns
# North: ['College Name', 'Student Name', 'Unnamed: 2', 'Student Email ID', 'Program(s)']
# Central: ['College Name', 'Student Name', 'Unnamed: 2', 'Student Email ID', 'Program(s)']

df_north = df_north.rename(columns={
    "College Name": "college_name",
    "Student Name": "student_name",
    "Unnamed: 2": "mobile_number",
    "Student Email ID": "student_email",
    "Program(s)": "program"
})

df_central = df_central.rename(columns={
    "College Name": "college_name",
    "Student Name": "student_name",
    "Unnamed: 2": "mobile_number",
    "Student Email ID": "student_email",
    "Program(s)": "program"
})

df_north["university"] = "Bengaluru North University"
df_central["university"] = "Bengaluru Central University"

# 2. Programme classification logic
def classify_programme(prog_str):
    if pd.isna(prog_str) or not str(prog_str).strip():
        return "UNKNOWN", "Empty/Missing"
    
    p = str(prog_str).strip()
    p_upper = p.upper()
    
    # Check for Postgraduate / Master's / PG Diploma / Ph.D
    # M.Com, M.Sc, M.A., MBA, MCA, M.Ed, LLM, MTTM, MSW, PG Diploma, M.Voc, etc.
    pg_patterns = [
        r"\bM\.?COM\b", r"\bM\.?SC\b", r"\bM\.?A\.?\b", r"\bMBA\b", r"\bMCA\b",
        r"\bM\.?ED\b", r"\bLL\.?M\b", r"\bMSW\b", r"\bMTTM\b", r"\bM\.?P\.?ED\b",
        r"\bM\.?VOC\b", r"\bPOST\s*GRADUATE\b", r"\bPG\s*DIPLOMA\b", r"\bMASTER\b",
        r"\bPH\.?D\b", r"\bM\.?PHIL\b"
    ]
    for pat in pg_patterns:
        if re.search(pat, p_upper):
            return "POSTGRADUATE", p

    # Check for Bachelor's / Undergraduate
    # B.Com, BBA, BCA, B.Sc, BA, BHM, B.Voc, B.Ed, LLB, BPT, etc.
    ug_patterns = [
        r"\bB\.?COM\b", r"\bBBA\b", r"\bBCA\b", r"\bB\.?SC\b", r"\bB\.?A\.?\b",
        r"\bBHM\b", r"\bB\.?VOC\b", r"\bB\.?ED\b", r"\bB\.?S\.?W\b", r"\bB\.?P\.?ED\b",
        r"\bB\.?V\.?A\b", r"\bBACHELOR\b", r"\bUNDER\s*GRADUATE\b", r"\bUG\b",
        r"\bB\.?L\.?I\.?SC\b", r"\bBALLB\b", r"\bBBA\s*LLB\b", r"\bB\.?DES\b"
    ]
    for pat in ug_patterns:
        if re.search(pat, p_upper):
            return "BACHELOR", p
            
    # Check for Diploma
    if re.search(r"\bDIPLOMA\b", p_upper):
        return "DIPLOMA", p

    # Check for Certificate
    if re.search(r"\bCERTIFICATE\b", p_upper):
        return "CERTIFICATE", p

    return "OTHER_UNCLASSIFIED", p

print("\n" + "=" * 80)
print("2. PROGRAMME CLASSIFICATION FOR NORTH MASTER")
print("=" * 80)
north_counts = Counter()
north_prog_details = defaultdict(int)
for prog in df_north["program"]:
    cat, name = classify_programme(prog)
    north_counts[cat] += 1
    north_prog_details[(cat, name)] += 1

for cat, count in north_counts.most_common():
    print(f"  {cat}: {count} ({count/len(df_north)*100:.2f}%)")

print("\nTop North Programmes by Category:")
for cat in ["BACHELOR", "POSTGRADUATE", "DIPLOMA", "CERTIFICATE", "OTHER_UNCLASSIFIED"]:
    progs_in_cat = [(name, cnt) for (c, name), cnt in north_prog_details.items() if c == cat]
    progs_in_cat.sort(key=lambda x: x[1], reverse=True)
    if progs_in_cat:
        print(f"\n  --- Category: {cat} (Total unique: {len(progs_in_cat)}) ---")
        for name, cnt in progs_in_cat[:15]:
            print(f"    - {name}: {cnt} records")

print("\n" + "=" * 80)
print("3. PROGRAMME CLASSIFICATION FOR CENTRAL MASTER")
print("=" * 80)
central_counts = Counter()
central_prog_details = defaultdict(int)
for prog in df_central["program"]:
    cat, name = classify_programme(prog)
    central_counts[cat] += 1
    central_prog_details[(cat, name)] += 1

for cat, count in central_counts.most_common():
    print(f"  {cat}: {count} ({count/len(df_central)*100:.2f}%)")

print("\nTop Central Programmes by Category:")
for cat in ["BACHELOR", "POSTGRADUATE", "DIPLOMA", "CERTIFICATE", "OTHER_UNCLASSIFIED"]:
    progs_in_cat = [(name, cnt) for (c, name), cnt in central_prog_details.items() if c == cat]
    progs_in_cat.sort(key=lambda x: x[1], reverse=True)
    if progs_in_cat:
        print(f"\n  --- Category: {cat} (Total unique: {len(progs_in_cat)}) ---")
        for name, cnt in progs_in_cat[:15]:
            print(f"    - {name}: {cnt} records")

print("\n" + "=" * 80)
print("4. COMBINED 55,713 RECORD CLASSIFICATION SUMMARY")
print("=" * 80)
total_ug = north_counts["BACHELOR"] + central_counts["BACHELOR"]
total_pg = north_counts["POSTGRADUATE"] + central_counts["POSTGRADUATE"]
total_dip = north_counts["DIPLOMA"] + central_counts["DIPLOMA"]
total_cert = north_counts["CERTIFICATE"] + central_counts["CERTIFICATE"]
total_other = north_counts["OTHER_UNCLASSIFIED"] + central_counts["OTHER_UNCLASSIFIED"]
total_all = len(df_north) + len(df_central)

print(f"Total Master Records: {total_all}")
print(f"  - Bachelor's (UG) Qualifying Records: {total_ug} ({total_ug/total_all*100:.2f}%)")
print(f"  - Postgraduate (PG) Excluded Records: {total_pg} ({total_pg/total_all*100:.2f}%)")
print(f"  - Diploma Excluded Records:          {total_dip} ({total_dip/total_all*100:.2f}%)")
print(f"  - Certificate Excluded Records:      {total_cert} ({total_cert/total_all*100:.2f}%)")
print(f"  - Other/Unclassified Records:        {total_other} ({total_other/total_all*100:.2f}%)")

print("\n" + "=" * 80)
print("5. FIELD EVIDENCE & COMPLETENESS IN 55,713 MASTER RECORDS")
print("=" * 80)
# Check non-empty values
for u_name, df_u in [("Bengaluru North University", df_north), ("Bengaluru Central University", df_central)]:
    print(f"\nUniversity: {u_name} (N = {len(df_u)})")
    for col in ["student_name", "student_email", "mobile_number", "college_name", "program"]:
        non_null = df_u[col].dropna().astype(str).str.strip()
        non_empty = non_null[non_null != ""].count()
        print(f"  {col}: {non_empty} non-empty ({non_empty/len(df_u)*100:.2f}%)")

print("\n" + "=" * 80)
print("6. CHECK PASSING YEAR EVIDENCE")
print("=" * 80)
# Is there any column or hidden info with passing year?
print("Checking column headers and sample content...")
for u_name, df_u in [("North", df_north), ("Central", df_central)]:
    print(f"\n{u_name} sample row values:")
    sample_first = df_u.iloc[0].to_dict()
    for k, v in sample_first.items():
        print(f"    {k}: {repr(v)}")

print("\n" + "=" * 80)
print("7. CHECK V6 PG-MERIT-LIST RECORDS (PRESERVATION AUDIT)")
print("=" * 80)
v6_path = r"output\undergraduate_v6\public_undergraduate_records.csv"
if os.path.exists(v6_path):
    df_v6 = pd.read_csv(v6_path)
    print(f"V6 File Exists at: {v6_path}")
    print(f"V6 Total Records: {len(df_v6)}")
    # Check degree levels in V6
    if "degree_level" in df_v6.columns:
        print("V6 Degree Level breakdown:\n", df_v6["degree_level"].value_counts())
    if "source_type" in df_v6.columns:
        print("V6 Source Type breakdown:\n", df_v6["source_type"].value_counts())
else:
    print(f"V6 file not found at {v6_path}")
