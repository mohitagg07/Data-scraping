import pdfplumber

pdf_chem = 'output/pdfs/BU_9d1526cf_media_to_upload1787824253.pdf'
with pdfplumber.open(pdf_chem) as pdf:
    for pidx, p in enumerate(pdf.pages):
        tables = p.extract_tables()
        for t in tables:
            # Look at title rows in t[:4]
            titles = [r[0] for r in t[:4] if r and r[0] and ('MERIT LIST' in str(r[0]) or 'QUOTA' in str(r[0]))]
            # Look at ranks in this table
            ranks = []
            for r in t:
                if r and r[0] and r[0].strip().isdigit():
                    ranks.append(int(r[0].strip()))
            print(f"Chem p.{pidx+1}: Titles={titles} | Ranks count={len(ranks)}, min={min(ranks) if ranks else None}, max={max(ranks) if ranks else None}")
