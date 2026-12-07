import pdfplumber

pdf_path = 'output/pdfs/BCU_fb165d0e_M.Com_Merit_List_-_BCU_Students.pdf'
with pdfplumber.open(pdf_path) as pdf:
    p0 = pdf.pages[0]
    words = p0.extract_words()
    header_words = [w for w in words if 160 <= w['top'] <= 230]
    for w in sorted(header_words, key=lambda w: (w['top'], w['x0'])):
        print(f"top={w['top']:5.1f}, x0={w['x0']:5.1f}, x1={w['x1']:5.1f}, text={w['text']}")
