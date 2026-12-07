import pandas as pd

raw_df = pd.read_csv("output/v10/extraction_audit.csv")
final_df = pd.read_csv("output/v10/combined_bcu_bu_contacts.csv")

print(f"Total raw extraction records: {len(raw_df)}")
print(f"Total final records: {len(final_df)}")

# Find which records in extraction_audit are not in combined_bcu_bu_contacts
raw_ids = set(raw_df["record_id"])
final_ids = set(final_df["full_name"] + "|" + final_df["course"] + "|" + final_df["source_document"])

print(f"Raw graduation year breakdown:")
print(raw_df["graduation_year"].value_counts())

diff_rows = raw_df[~raw_df["graduation_year"].isin([2025, 2026])]
print(f"\nNon 2025/2026 records in raw extractions ({len(diff_rows)}):")
for _, r in diff_rows.iterrows():
    print(f"  {r['full_name']} | Year: {r['graduation_year']} | Course: {r['course']} | Doc: {r['source_document']}")
