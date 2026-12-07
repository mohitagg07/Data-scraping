import pandas as pd
import re

df_colleges = pd.read_csv('output/college_master.csv', low_memory=False)
df_students = pd.read_csv('clean_bachelors_master.csv', low_memory=False)

print(f"Total students in clean_bachelors_master: {len(df_students)}")
print(f"Unique colleges in clean_bachelors_master: {df_students['college_name'].nunique()}")

def normalize_key(val):
    if val is None or pd.isna(val):
        return ""
    return re.sub(r"[^a-z0-9]", "", str(val).lower())

grouped = df_students.groupby("college_name").size().to_dict()
norm_students = {normalize_key(k): (k, v) for k, v in grouped.items()}

matched_exact = 0
matched_sub = 0
unmatched = 0

for _, row in df_colleges.iterrows():
    cname = str(row['college_name']).strip()
    cnk = normalize_key(cname)
    if cnk in norm_students:
        matched_exact += 1
    else:
        found = False
        for sk, (orig, cnt) in norm_students.items():
            if len(sk) > 10 and len(cnk) > 10 and (sk in cnk or cnk in sk):
                matched_sub += 1
                found = True
                break
        if not found:
            unmatched += 1

print(f"College master matching against published registry:")
print(f"  - Matched Exact: {matched_exact}")
print(f"  - Matched Substring: {matched_sub}")
print(f"  - Total Matched: {matched_exact + matched_sub}")
print(f"  - Unmatched (Unknown Enrollment): {unmatched}")
