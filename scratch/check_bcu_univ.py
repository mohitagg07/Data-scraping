import pdfplumber

pdf_path = 'output/pdfs/BCU_fb165d0e_M.Com_Merit_List_-_BCU_Students.pdf'

with pdfplumber.open(pdf_path) as pdf:
    for page_idx, page in enumerate(pdf.pages):
        words = page.extract_words()
        cutoff = 230 if page_idx == 0 else 165
        page_words = [w for w in words if w['top'] >= cutoff and w['top'] < 535]
        
        years = [w for w in page_words if 390 <= w['x0'] <= 425 and any(c.isdigit() for c in w['text'])]
        for y in sorted(years, key=lambda w: w['top']):
            row_words = [w for w in page_words if abs(w['top'] - y['top']) < 18]
            univ_words = [w for w in row_words if 340 <= w['x0'] <= 390]
            univ_text = ' '.join(w['text'] for w in sorted(univ_words, key=lambda w: (w['top'], w['x0'])))
            print(f"Page {page_idx+1} | y={y['top']:5.1f} | Univ: '{univ_text}'")
