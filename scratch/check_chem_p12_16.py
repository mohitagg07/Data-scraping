import pdfplumber

pdf_chem = 'output/pdfs/BU_9d1526cf_media_to_upload1787824253.pdf'
with pdfplumber.open(pdf_chem) as pdf:
    for pidx in range(11, len(pdf.pages)):
        p = pdf.pages[pidx]
        print(f"\n=== Chemistry Page {pidx+1} ===")
        tables = p.extract_tables()
        for t in tables:
            print("Row 0:", t[0])
            if len(t) > 1:
                print("Row 1:", t[1])
