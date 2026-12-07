import pdfplumber

pdf_chem = 'output/pdfs/BU_9d1526cf_media_to_upload1787824253.pdf'
with pdfplumber.open(pdf_chem) as pdf:
    for pidx, page in enumerate(pdf.pages):
        tables = page.extract_tables()
        for t in tables:
            header_row = None
            for row_idx, r in enumerate(t[:3]):
                if r and any("Candidate" in str(cell) for cell in r if cell):
                    header_row = r
                    break
            print(f"Chem p.{pidx+1}: tables={len(tables)}, header_found={header_row is not None}")
            if not header_row and t:
                print(f"  First row of t: {t[0][:5]}")
