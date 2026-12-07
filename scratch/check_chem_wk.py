import pdfplumber

pdf_chem = 'output/pdfs/BU_9d1526cf_media_to_upload1787824253.pdf'
with pdfplumber.open(pdf_chem) as pdf:
    for pidx in [3, 4, 9, 10]: # pages 4, 5, 10, 11
        p = pdf.pages[pidx]
        tables = p.extract_tables()
        for t in tables:
            print(f"\n=== Chem Page {pidx+1} ===")
            for r in t[:5]:
                print(r)
