import pandas as pd
from pathlib import Path
import pdfplumber

# Let's inspect V6 records, V10 audit, and the source PDFs for these 8 pairs

# 1. Inspect V6 records for Bindu C, Dhanush P, Jagruthi G K
df_v6 = pd.read_csv('output/undergraduate_v6/public_undergraduate_records.csv', dtype=str)
for name in ['Bindu C', 'Dhanush P', 'Jagruthi G K']:
    sub = df_v6[df_v6['full_name'] == name]
    print(f"\n=== V6 Records for {name} ===")
    for _, r in sub.iterrows():
        print(dict(r[['record_id', 'full_name', 'qualifying_university', 'programme', 'source_document_title', 'pdf_page_number', 'source_rank', 'application_id']]))

# 2. Inspect V10 academic extraction audit or PDF extraction for Megha, Kashinath, Keerthana R, Rakshitha K, Ramya N
df_v10_audit = pd.read_csv('output/v10/extraction_audit.csv', dtype=str)
for name in ['Kashinath', 'Megha', 'Keerthana R', 'Rakshitha K', 'Ramya N']:
    sub = df_v10_audit[df_v10_audit['full_name'] == name]
    print(f"\n=== V10 Audit Records for {name} ===")
    for _, r in sub.iterrows():
        print(dict(r[['record_id', 'full_name', 'university', 'course', 'source_document', 'source_page', 'source_rank', 'application_id']]))
