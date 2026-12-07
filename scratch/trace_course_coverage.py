import pandas as pd
from collections import defaultdict

# 1. Load V6 records (contains BCU Commerce, BU Math, BU Chem, BU Phys)
df_v6 = pd.read_csv('output/undergraduate_v6/public_undergraduate_records.csv', dtype=str)

# 2. Load V10 extracted records or raw PDFs
df_comb = pd.read_csv('output/v10_1/corrected_combined_contacts.csv', dtype=str)

print("=== V6 Breakdown ===")
for doc, group in df_v6.groupby('source_document_title'):
    print(f"\nDocument: {doc}")
    print(f"Total rows in V6: {len(group)}")
    for prog, pgroup in group.groupby('programme'):
        years = pgroup['ug_year_of_completion'].value_counts().to_dict()
        print(f"  Programme: {prog} -> {len(pgroup)} rows. Years: {years}")

print("\n=== Combined Contacts (Final 546) Breakdown ===")
for (uni, doc), group in df_comb.groupby(['university', 'source_document']):
    print(f"\n{uni} | {doc}")
    print(f"Total in combined: {len(group)}")
    for prog, pgroup in group.groupby('course'):
        years = pgroup['graduation_year'].value_counts(dropna=False).to_dict()
        print(f"  Course: {prog} -> {len(pgroup)} rows. Years: {years}")
