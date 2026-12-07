import pdfplumber

pdf_phys = 'output/pdfs/BU_cd35c29b_media_to_upload1788158001.pdf'
with pdfplumber.open(pdf_phys) as pdf:
    for pidx, p in enumerate(pdf.pages):
        tables = p.extract_tables()
        for t in tables:
            print(f"=== Physics Page {pidx+1} (table length {len(t)}) ===")
            for r in t:
                # print rank, name, univ, remarks
                if r and len(r) > 12:
                    print(f"  Rank: {str(r[0]):4} | Name: {str(r[3]):25} | Univ: {str(r[12]):25} | Marks: {str(r[6])}/{str(r[7])} | Rem: {str(r[14])[:25]}")
