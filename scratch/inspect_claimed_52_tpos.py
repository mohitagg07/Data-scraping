import pandas as pd

df = pd.read_csv('output/v10_7/college_partnership_prospects.csv')
tpo_df = df[df['contact_status'] == 'VERIFIED_OFFICIAL_TPO']
print(f"Total TPO rows in prospects: {len(tpo_df)}")

for i, (_, row) in enumerate(tpo_df.iterrows()):
    print(f"{i+1:2d}. {row['college_name'][:35]:<35} | {row['official_contact_designation'][:30]:<30} | {row['official_institutional_email']:<30} | {row['official_office_phone']:<15} | {row['source_url']}")
