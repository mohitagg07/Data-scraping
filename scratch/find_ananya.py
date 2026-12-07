import pdfplumber

pdf_path = 'output/pdfs/BCU_fb165d0e_M.Com_Merit_List_-_BCU_Students.pdf'
with pdfplumber.open(pdf_path) as pdf:
    p1 = pdf.pages[1]
    for w in p1.extract_words():
        if any(k in w['text'] for k in ['Ananya', 'Chandawar', '36983', '8']):
            print(f"top={w['top']:5.1f}, x0={w['x0']:5.1f}, x1={w['x1']:5.1f}: '{w['text']}'")
