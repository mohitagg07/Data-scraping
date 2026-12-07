import pdfplumber
import re

pdf_chem = 'output/pdfs/BU_9d1526cf_media_to_upload1787824253.pdf'
chem_rows = []

with pdfplumber.open(pdf_chem) as pdf:
    for pidx, page in enumerate(pdf.pages):
        tables = page.extract_tables()
        for t in tables:
            # First row is title, second row is headers
            start_row = 2 if pidx == 0 else 0
            for r in t[start_row:]:
                if not r or len(r) < 17:
                    continue
                rank = r[0]
                name = r[4]
                year = r[6]
                bsc_marks = r[14]
                bsc_max = r[15]
                bsc_pct = r[16]
                
                if not rank or 'Rank' in rank or not name:
                    continue
                
                # Check if rank is a number
                rank_digits = re.findall(r'\d+', rank)
                if not rank_digits:
                    continue
                
                chem_rows.append({
                    "rank": int(rank_digits[0]),
                    "name": name.strip(),
                    "year": int(year.strip()) if year and year.strip().isdigit() else None,
                    "bsc_marks": bsc_marks,
                    "bsc_max": bsc_max,
                    "bsc_pct": bsc_pct,
                    "page": pidx + 1
                })

print(f"Total BU Chemistry candidates extracted: {len(chem_rows)}")
print("First 5:")
for r in chem_rows[:5]:
    print(" ", r)
print("Last 5:")
for r in chem_rows[-5:]:
    print(" ", r)
