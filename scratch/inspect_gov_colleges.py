import pandas as pd

df = pd.read_csv('output/college_master.csv', low_memory=False)
gov_mask = df['college_type'].str.contains('Government', case=False, na=False) | \
           df['management_type'].str.contains('Government', case=False, na=False) | \
           df['college_name'].str.contains('Government|GFGC|Govt', case=False, na=False)

gov_colleges = df[gov_mask]
print(f"Total Government colleges found in college_master.csv: {len(gov_colleges)}")
for i, (_, row) in enumerate(gov_colleges.iterrows()):
    print(f"{i+1:2d}. [{row['university'][:3]}] {row['college_code']} | {row['college_name'][:40]:<40} | {row['general_email']} | {row['institutional_phone']} | {row['official_website']}")
