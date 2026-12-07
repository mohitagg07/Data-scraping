import pdfplumber

pdf_path = 'output/pdfs/BCU_fb165d0e_M.Com_Merit_List_-_BCU_Students.pdf'
with pdfplumber.open(pdf_path) as pdf:
    for page_idx in range(1, 11):
        p = pdf.pages[page_idx]
        header_words = [w for w in p.extract_words() if 'BCU-' in w['text'] or 'KARNATAKA' in w['text'] or 'STUDENTS' in w['text']]
        max_header_top = max([w['bottom'] for w in header_words]) if header_words else 165
        print(f"Page {page_idx+1} header bottom: {max_header_top:.1f}")
