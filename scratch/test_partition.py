import pdfplumber

pdf_path = 'output/pdfs/BCU_fb165d0e_M.Com_Merit_List_-_BCU_Students.pdf'

with pdfplumber.open(pdf_path) as pdf:
    p1 = pdf.pages[1]
    words = p1.extract_words()
    cutoff = 165
    page_words = [w for w in words if w['top'] >= cutoff and w['top'] < 535]
    years = sorted([w for w in page_words if 390 <= w['x0'] <= 425 and any(c.isdigit() for c in w['text'])], key=lambda w: w['top'])
    
    # Calculate boundaries
    bounds = [cutoff]
    for i in range(len(years) - 1):
        bounds.append((years[i]['top'] + years[i+1]['top']) / 2.0)
    bounds.append(535.0)
    
    for i in range(len(years)):
        top_lim = bounds[i]
        bot_lim = bounds[i+1]
        row_words = [w for w in page_words if top_lim <= w['top'] < bot_lim]
        name_words = [w for w in row_words if 160 <= w['x0'] <= 268]
        # Sort name words: first group by line if difference in top > 4, then by x0
        lines = []
        for nw in sorted(name_words, key=lambda w: (w['top'], w['x0'])):
            if not lines or abs(nw['top'] - lines[-1][0]['top']) > 5:
                lines.append([nw])
            else:
                lines[-1].append(nw)
        # join lines in order
        name_parts = []
        for l in lines:
            name_parts.append(' '.join(w['text'] for w in sorted(l, key=lambda w: w['x0'])))
        full_name = ' '.join(name_parts)
        print(f"Row {i+1} (top {top_lim:.1f} to {bot_lim:.1f}): Name = '{full_name}'")
