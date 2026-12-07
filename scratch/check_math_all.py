import pdfplumber
import re

pdf_math = 'output/pdfs/BU_6f02ee2e_media_to_upload1788180811.pdf'
with pdfplumber.open(pdf_math) as pdf:
    print(f"=== BU Math: {len(pdf.pages)} pages ===")
    for pidx, page in enumerate(pdf.pages):
        tables = page.extract_tables()
        for t in tables:
            rows = [r for r in t if r and len(r) > 10 and r[1] and r[1].strip().isdigit()]
            print(f"Page {pidx+1}: {len(rows)} data rows")
            if rows:
                print(f"  First: Rank {rows[0][1]} | Name: '{rows[0][4]}' | Univ: {rows[0][8]} | Year: {rows[0][10]}")
                print(f"  Last:  Rank {rows[-1][1]} | Name: '{rows[-1][4]}' | Univ: {rows[-1][8]} | Year: {rows[-1][10]}")
