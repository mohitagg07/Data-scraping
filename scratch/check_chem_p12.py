import pdfplumber

pdf_chem = 'output/pdfs/BU_9d1526cf_media_to_upload1787824253.pdf'
with pdfplumber.open(pdf_chem) as pdf:
    p11 = pdf.pages[11] # page 12
    tables = p11.extract_tables()
    for t in tables:
        for r in t:
            print(r)
