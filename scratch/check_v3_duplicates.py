import pandas as pd

df = pd.read_csv('output/undergraduate_v3/public_undergraduate_records.csv')
name_counts = df['full_name'].str.lower().value_counts()
duplicates = name_counts[name_counts > 1]
print("Duplicate names in V3 public records:")
for name, cnt in duplicates.items():
    sub = df[df['full_name'].str.lower() == name]
    print(f"\n--- Name '{name}' appears {cnt} times ---")
    for _, r in sub.iterrows():
        print(f"  Doc: {r['source_document_title'][:40]} | p.{r['pdf_page_number']} | Rank: {r['source_rank']} | Year: {r['ug_year_of_completion']}")
