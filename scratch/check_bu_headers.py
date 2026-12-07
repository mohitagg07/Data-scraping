import pdfplumber

bu_pdfs = [
    'BU_9d1526cf_media_to_upload1787824253.pdf',
    'BU_6f02ee2e_media_to_upload1788180811.pdf',
    'BU_cd35c29b_media_to_upload1788158001.pdf'
]

for fname in bu_pdfs:
    path = f'output/pdfs/{fname}'
    print(f"\n==================== {fname} ====================")
    with pdfplumber.open(path) as pdf:
        p0 = pdf.pages[0]
        text = p0.extract_text()
        lines = [l.strip() for l in text.split('\n') if l.strip()]
        for l in lines[:15]:
            print("  ", l)
