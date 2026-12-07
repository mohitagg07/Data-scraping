import pdfplumber

pdf_math = 'output/pdfs/BU_6f02ee2e_media_to_upload1788180811.pdf'
with pdfplumber.open(pdf_math) as pdf:
    for pidx in range(2):
        tables = pdf.pages[pidx].extract_tables()
        for t in tables:
            for r in t:
                if r and len(r) > 1 and r[1] and r[1].strip().isdigit():
                    print(f"p.{pidx+1}: Rank {r[1]} | Name: {r[4]} | Univ: {r[8]} | Degree: {r[9]} | Year: {r[10]}")
