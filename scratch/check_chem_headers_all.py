import pdfplumber

pdf_chem = 'output/pdfs/BU_9d1526cf_media_to_upload1787824253.pdf'

with pdfplumber.open(pdf_chem) as pdf:
    for pidx in range(len(pdf.pages)):
        p = pdf.pages[pidx]
        tables = p.extract_tables()
        for t in tables:
            first_row = str(t[0][:3]) if t else ""
            second_row = str(t[1][:3]) if len(t) > 1 else ""
            print(f"p.{pidx+1}: r0={first_row[:60]} | r1={second_row[:60]}")
