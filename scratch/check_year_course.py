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
    for page_idx, page in enumerate(pdf.pages):
        words = page.extract_words()
        cutoff = 230 if page_idx == 0 else 165
        page_words = [w for w in words if w['top'] >= cutoff and w['top'] < 535]
        
        # Let's inspect words in year (390-425) and course (425-468)
        year_course_words = [w for w in page_words if 380 <= w['x0'] <= 470]
        print(f"\n=== Page {page_idx+1} Year & Course words ===")
        for w in sorted(year_course_words, key=lambda w: w['top']):
            print(f"  top={w['top']:5.1f}, x0={w['x0']:5.1f}-{w['x1']:5.1f}: '{w['text']}'")
