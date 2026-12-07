import pdfplumber

pdf_path = 'output/pdfs/BCU_fb165d0e_M.Com_Merit_List_-_BCU_Students.pdf'
with pdfplumber.open(pdf_path) as pdf:
    for page_idx in range(5):
        page = pdf.pages[page_idx]
        words = page.extract_words()
        cutoff = 230 if page_idx == 0 else 165
        page_words = [w for w in words if w['top'] >= cutoff and w['top'] < 535]
        left_words = [w for w in page_words if w['x0'] < 270]
        print(f"\n==================== PAGE {page_idx+1} ====================")
        for w in sorted(left_words, key=lambda w: w['top']):
            print(f"  top={w['top']:5.1f}, x0={w['x0']:5.1f}-{w['x1']:5.1f}: '{w['text']}'")
