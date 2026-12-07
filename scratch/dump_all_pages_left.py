import pdfplumber
import re

pdf_path = 'output/pdfs/BCU_fb165d0e_M.Com_Merit_List_-_BCU_Students.pdf'

COLUMNS = [
    ("rank", 45, 98),
    ("app_id", 98, 160),
    ("name", 160, 268),
    ("category", 268, 295),
    ("gender", 295, 320),
    ("dnd", 320, 340),
    ("university", 340, 390),
    ("year", 390, 425),
    ("course", 425, 468),
    ("tot_marks1", 468, 502),
    ("marks1", 502, 542),
    ("pct1", 542, 582),
    ("tot_marks2", 582, 618),
    ("marks2", 618, 652),
    ("pct2", 652, 692),
    ("supernumerary", 692, 735),
    ("remarks", 735, 830),
]

with pdfplumber.open(pdf_path) as pdf:
    total_found = 0
    for page_idx, page in enumerate(pdf.pages):
        words = page.extract_words()
        cutoff = 230 if page_idx == 0 else 165
        page_words = [w for w in words if w['top'] >= cutoff and w['top'] < 535]
        
        # Let's see the words in app_id column or rank column
        # In this PDF, each candidate has an entry in rank column (45-98) or app_id column (98-160)
        # Let's find row clusters by looking at app_id or rank
        # Let's print out all words in x0 < 270 on this page sorted by top
        print(f"\n==================== PAGE {page_idx+1} ====================")
        left_words = [w for w in page_words if w['x0'] < 270]
        # Group by vertical proximity (within 10-15 pt of each other)
        # But wait, multi-line names: name can have two lines! E.g. top=173.5 'Ananya', top=187.2 'Chandawar'.
        for w in sorted(left_words, key=lambda w: w['top']):
            print(f"  top={w['top']:5.1f}, x0={w['x0']:5.1f}-{w['x1']:5.1f}: '{w['text']}'")
