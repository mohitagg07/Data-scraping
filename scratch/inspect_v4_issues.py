import pdfplumber

# 1. Navya L on BCU p.1
pdf_bcu = 'output/pdfs/BCU_fb165d0e_M.Com_Merit_List_-_BCU_Students.pdf'
with pdfplumber.open(pdf_bcu) as pdf:
    p0 = pdf.pages[0]
    words = [w for w in p0.extract_words() if 320 <= w['top'] <= 345]
    print('=== Navya L words on p.1 ===')
    for w in sorted(words, key=lambda w: w['x0']):
        print(f"{w['x0']:5.1f}-{w['x1']:5.1f} top={w['top']:5.1f}: '{w['text']}'")

# 2. BU Physics: Ashwini Bai & Venkatesh Malegouda
pdf_phys = 'output/pdfs/BU_cd35c29b_media_to_upload1788158001.pdf'
with pdfplumber.open(pdf_phys) as pdf:
    print('\n=== BU Physics Ashwini, Venkatesh, Akarsh, Sandhya ===')
    for pidx, p in enumerate(pdf.pages):
        tables = p.extract_tables()
        for t in tables:
            for r in t:
                if any(k in str(r) for k in ['Ashwini', 'Venkatesh', 'Akarsh', 'Sandhya']):
                    print(f"Phys p.{pidx+1}: {r}")

# 3. Check Sandhya S and Akarsh in other PDFs
for fname in ['BU_9d1526cf_media_to_upload1787824253.pdf', 'BU_6f02ee2e_media_to_upload1788180811.pdf', 'BCU_fb165d0e_M.Com_Merit_List_-_BCU_Students.pdf']:
    path = f'output/pdfs/{fname}'
    with pdfplumber.open(path) as pdf:
        for pidx, p in enumerate(pdf.pages):
            txt = p.extract_text() or ''
            for name in ['Akarsh', 'Sandhya S', 'Sandhya.R']:
                if name in txt:
                    print(f"{fname} p.{pidx+1} contains '{name}'")
