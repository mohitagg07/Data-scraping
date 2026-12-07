import pdfplumber

pdf_phys = 'output/pdfs/BU_cd35c29b_media_to_upload1788158001.pdf'
with pdfplumber.open(pdf_phys) as pdf:
    for pidx, p in enumerate(pdf.pages):
        tables = p.extract_tables()
        for t in tables:
            for r in t[2:]:
                if r[12] and 'Bangalore University' in r[12]:
                    print(f"BU Phys: Rank {r[0]} | Name: '{r[3]}' | App: {r[2]} | Marks: {r[6]}/{r[7]} | Optional: {r[9]}/{r[10]} | Remarks: {r[14]}")
