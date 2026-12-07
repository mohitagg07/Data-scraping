import pdfplumber
import re

# 1. Chemistry BU_9d1526cf
pdf_chem = 'output/pdfs/BU_9d1526cf_media_to_upload1787824253.pdf'
with pdfplumber.open(pdf_chem) as pdf:
    print(f"=== BU Chemistry: {len(pdf.pages)} pages ===")
    p0 = pdf.pages[0]
    tables = p0.extract_tables()
    print("Tables on p0:", len(tables))
    if tables:
        print("Header row:", tables[0][0])
        print("Data row 1:", tables[0][1])

# 2. Physics BU_cd35c29b
pdf_phys = 'output/pdfs/BU_cd35c29b_media_to_upload1788158001.pdf'
with pdfplumber.open(pdf_phys) as pdf:
    print(f"=== BU Physics: {len(pdf.pages)} pages ===")
    p0 = pdf.pages[0]
    tables = p0.extract_tables()
    print("Tables on p0:", len(tables))
    if tables:
        print("Header row:", tables[0][0])
        print("Data row 1:", tables[0][1])

# 3. Math BU_6f02ee2e
pdf_math = 'output/pdfs/BU_6f02ee2e_media_to_upload1788180811.pdf'
with pdfplumber.open(pdf_math) as pdf:
    print(f"=== BU Math: {len(pdf.pages)} pages ===")
    p0 = pdf.pages[0]
    tables = p0.extract_tables()
    print("Tables on p0:", len(tables))
    if tables:
        print("Header row:", tables[0][0])
        print("Data row 1:", tables[0][1])
