import pdfplumber
import re

# Inspect BU Physics
pdf_phys = 'output/pdfs/BU_cd35c29b_media_to_upload1788158001.pdf'
with pdfplumber.open(pdf_phys) as pdf:
    for pidx, p in enumerate(pdf.pages):
        tables = p.extract_tables()
        for t in tables:
            for r in t[2:6]:
                print(f"Phys p.{pidx+1}: {r[0]} | {r[3]} | Univ: {r[12]}")

# Inspect BU Math
pdf_math = 'output/pdfs/BU_6f02ee2e_media_to_upload1788180811.pdf'
with pdfplumber.open(pdf_math) as pdf:
    for pidx, p in enumerate(pdf.pages[:2]):
        tables = p.extract_tables()
        for t in tables:
            for r in t[2:6]:
                # r[4] is Name, r[8] is Univ, r[9] is Qual Exam, r[10] is Pass Year
                print(f"Math p.{pidx+1}: Rank {r[1]} | Name: {r[4]} | Univ: {r[8]} | Degree: {r[9]} | Year: {r[10]}")
