import pdfplumber
import re

pdf_path = 'output/pdfs/BCU_fb165d0e_M.Com_Merit_List_-_BCU_Students.pdf'

with pdfplumber.open(pdf_path) as pdf:
    for page_idx, page in enumerate(pdf.pages):
        words = page.extract_words()
        cutoff = 230 if page_idx == 0 else 165
        page_words = [w for w in words if w['top'] >= cutoff and w['top'] < 535]
        
        # Candidate rows can be identified by the y-position of their rank or app_id or name
        # Let's inspect the y-centers of candidates on this page
        # In this PDF, the rank words are in x: 45 to 105
        # App ID words are in x: 105 to 160
        # Name words are in x: 160 to 268
        # Year words are in x: 390 to 425
        # Let's see the year words on each page - each candidate has exactly one year of completion!
        years = [w for w in page_words if 390 <= w['x0'] <= 425 and re.search(r'\d{2,4}', w['text'])]
        ranks = [w for w in page_words if 45 <= w['x0'] <= 105]
        print(f"Page {page_idx+1}: {len(ranks)} rank words, {len(years)} year words")
        for y in sorted(years, key=lambda w: w['top']):
            # Find words near this y (within -15 to +20)
            row_words = [w for w in page_words if abs(w['top'] - y['top']) < 18]
            # Name words
            name_words = [w for w in row_words if 160 <= w['x0'] <= 268]
            name_text = ' '.join(w['text'] for w in sorted(name_words, key=lambda w: (w['top'], w['x0'])))
            # Course words
            course_words = [w for w in row_words if 425 <= w['x0'] <= 468]
            course_text = ' '.join(w['text'] for w in sorted(course_words, key=lambda w: (w['top'], w['x0'])))
            # Rank words
            r_words = [w for w in row_words if 45 <= w['x0'] <= 105]
            r_text = ' '.join(w['text'] for w in r_words)
            print(f"  y={y['top']:5.1f} | Rank: {r_text:6} | Name: {name_text:25} | Course: {course_text:10} | Year: {y['text']}")
