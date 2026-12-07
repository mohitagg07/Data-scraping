import pdfplumber

pdf_path = 'output/pdfs/BCU_fb165d0e_M.Com_Merit_List_-_BCU_Students.pdf'
with pdfplumber.open(pdf_path) as pdf:
    for p_idx, page in enumerate(pdf.pages):
        words = page.extract_words()
        lines = []
        for w in sorted(words, key=lambda w: (w['top'], w['x0'])):
            if not lines or abs(w['top'] - lines[-1][0]['top']) > 3.5:
                lines.append([w])
            else:
                lines[-1].append(w)
        
        print(f"=== Page {p_idx+1}: {len(lines)} visual lines ===")
        for line in lines:
            txt = ' '.join(w['text'] for w in line)
            top = line[0]['top']
            if top > 180: # Below header
                print(f"  [{top:5.1f}] {txt}")
