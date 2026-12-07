import os
import glob
import re
import sqlite3
import pandas as pd

ROOT = r"c:\Users\mohit\Desktop\BCU_BU_Research_Scraper"
DOWNLOADS = r"C:\Users\mohit\Downloads"

print("=" * 80)
print("COMPREHENSIVE DATASET DISCOVERY & AUDIT")
print("=" * 80)

candidate_files = []

# 1. Downloads folder files (North & Central master & sample workbooks)
for pattern in ["*bang*north*.xlsx", "*bang*central*.xlsx"]:
    for fp in glob.glob(os.path.join(DOWNLOADS, pattern)):
        candidate_files.append(("Downloads", fp))

# 2. Workspace inputs/ and data/ and output/ and root
for folder in ["inputs", "data", "output", ""]:
    target_dir = os.path.join(ROOT, folder) if folder else ROOT
    for ext in ["*.csv", "*.xlsx", "*.db"]:
        for fp in glob.glob(os.path.join(target_dir, ext)):
            candidate_files.append((folder or "root", fp))

# 3. undergraduate_v6
v6_dir = os.path.join(ROOT, "output", "undergraduate_v6")
if os.path.exists(v6_dir):
    for fp in glob.glob(os.path.join(v6_dir, "*.csv")):
        candidate_files.append(("output/undergraduate_v6", fp))

results = []

def normalize_phone_simple(val):
    if pd.isna(val) or not str(val).strip():
        return ""
    digits = re.sub(r"\D+", "", str(val))
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    return digits if len(digits) == 10 else ""

def normalize_email_simple(val):
    if pd.isna(val) or not str(val).strip():
        return ""
    s = str(val).strip().lower()
    return s if "@" in s and "." in s.split("@")[-1] else ""

def find_col(columns, keywords, exclude=None):
    exclude = exclude or []
    for c in columns:
        cl = str(c).lower()
        if any(k in cl for k in keywords):
            if not any(x in cl for x in exclude):
                return c
    return None

for cat, fp in candidate_files:
    fname = os.path.basename(fp)
    if fname.endswith(".db"):
        try:
            conn = sqlite3.connect(fp)
            conn.row_factory = sqlite3.Row
            tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
            for tbl in tables:
                df = pd.read_sql_query(f"SELECT * FROM {tbl}", conn)
                results.append({
                    "location": cat,
                    "filename": f"{fname}:{tbl}",
                    "total_records": len(df),
                    "columns": df.columns.tolist(),
                    "df": df
                })
            conn.close()
        except Exception as e:
            pass
    elif fname.endswith(".xlsx"):
        try:
            df_test = pd.read_excel(fp, nrows=5)
            has_header = any("name" in str(c).lower() or "college" in str(c).lower() for c in df_test.columns)
            if has_header:
                df = pd.read_excel(fp)
            else:
                df = pd.read_excel(fp, header=None)
            results.append({
                "location": cat,
                "filename": fname,
                "total_records": len(df),
                "columns": [str(c) for c in df.columns],
                "df": df
            })
        except Exception as e:
            pass
    elif fname.endswith(".csv"):
        try:
            df = pd.read_csv(fp, low_memory=False)
            results.append({
                "location": cat,
                "filename": fname,
                "total_records": len(df),
                "columns": df.columns.tolist(),
                "df": df
            })
        except Exception as e:
            pass

print(f"{'Location':<22} | {'Filename':<35} | {'Records':<8} | {'Names':<8} | {'Emails':<8} | {'Mobiles':<8} | {'Colleges':<8} | {'Years':<8} | {'All 5 Complete':<14}")
print("-" * 135)

for r in results:
    df = r["df"]
    
    name_col = find_col(df.columns, ["student_name", "full_name", "student name", "name"], exclude=["college", "file", "user", "department", "prov"])
    email_col = find_col(df.columns, ["student_email", "student email", "email_id", "email"], exclude=["status", "consent", "valid", "check"])
    phone_col = find_col(df.columns, ["mobile_number", "mobile", "phone_number", "phone", "contact_no"], exclude=["status", "consent", "valid", "check", "prov"])
    college_col = find_col(df.columns, ["college_name", "college name", "undergraduate_college_name", "college", "institution"], exclude=["code", "options"])
    year_col = find_col(df.columns, ["passing_year", "graduation_year", "year_of_completion", "passing year"], exclude=["status", "prov", "evidence"])

    # Handle headerless sample Excel files
    if r["filename"].endswith(".xlsx") and any("Unnamed" in str(c) or isinstance(c, int) for c in df.columns):
        if len(df.columns) == 5:
            college_col = df.columns[0]
            name_col = df.columns[1]
            phone_col = df.columns[2]
            email_col = df.columns[3]
            year_col = None

    name_count = df[name_col].dropna().astype(str).str.strip().ne("").sum() if name_col is not None else 0
    email_count = df[email_col].dropna().apply(normalize_email_simple).ne("").sum() if email_col is not None else 0
    phone_count = df[phone_col].dropna().apply(normalize_phone_simple).ne("").sum() if phone_col is not None else 0
    college_count = df[college_col].dropna().astype(str).str.strip().ne("").sum() if college_col is not None else 0
    year_count = df[year_col].dropna().astype(str).str.strip().ne("").sum() if year_col is not None else 0

    all_5_count = 0
    if name_col is not None and email_col is not None and phone_col is not None and college_col is not None and year_col is not None:
        valid_name = df[name_col].fillna("").astype(str).str.strip().ne("")
        valid_email = df[email_col].fillna("").apply(normalize_email_simple).ne("")
        valid_phone = df[phone_col].fillna("").apply(normalize_phone_simple).ne("")
        valid_college = df[college_col].fillna("").astype(str).str.strip().ne("")
        valid_year = df[year_col].fillna("").astype(str).str.strip().ne("")
        all_5_count = (valid_name & valid_email & valid_phone & valid_college & valid_year).sum()

    print(f"{r['location']:<22} | {r['filename']:<35} | {r['total_records']:<8} | {name_count:<8} | {email_count:<8} | {phone_count:<8} | {college_count:<8} | {year_count:<8} | {all_5_count:<14}")
