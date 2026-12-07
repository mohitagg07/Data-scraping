import pandas as pd

df = pd.read_csv("output/v10/duplicate_contacts.csv")
for app_id in ['BU 62', 'BU 82', 'BU 11', '3759817', '3782655', '3783033']:
    sub = df[df['application_id'] == app_id]
    print(f"=== App ID: {app_id} ===")
    for _, r in sub.iterrows():
        print(f"  {r['full_name']} | {r['source_document']}")
