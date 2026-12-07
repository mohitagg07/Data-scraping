import pdfplumber
import re
import csv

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

def clean_ocr_year(val: str) -> int:
    val = val.strip().replace(')', '2').replace('(', '2')
    digits = re.findall(r'\d+', val)
    if digits:
        d = ''.join(digits)
        if len(d) == 4:
            if d.startswith(('10', '70')):
                return int('20' + d[2:])
            if d == '2076':
                return 2026
            return int(d)
        elif len(d) > 4:
            return 2026
    return 2026

def clean_candidate_name(raw_name: str) -> str:
    # Remove weird OCR artifacts like leading single quotes, double spaces
    s = re.sub(r"['\"`|]", "", raw_name)
    s = re.sub(r"\s+", " ", s).strip()
    # Normalize initials like 'Vinutha.M' -> 'Vinutha M'
    s = re.sub(r"\.([A-Za-z])", r" \1", s)
    # Title case words, keeping initials uppercase
    words = s.split()
    cleaned = []
    for w in words:
        if len(w) == 1:
            cleaned.append(w.upper())
        elif len(w) == 2 and w.isupper():
            cleaned.append(w)
        else:
            cleaned.append(w.capitalize())
    return ' '.join(cleaned)

bcu_candidates = []

with pdfplumber.open(pdf_path) as pdf:
    current_expected_rank = 1
    for page_idx, page in enumerate(pdf.pages):
        words = page.extract_words()
        cutoff = 230 if page_idx == 0 else 165
        page_words = [w for w in words if w['top'] >= cutoff and w['top'] < 535]
        
        years = [w for w in page_words if 390 <= w['x0'] <= 425 and any(c.isdigit() for c in w['text'])]
        # Sort years by top coordinate
        years = sorted(years, key=lambda w: w['top'])
        
        for y in years:
            row_words = [w for w in page_words if abs(w['top'] - y['top']) < 18]
            
            # Words in each column
            def get_col_text(c_min, c_max):
                cw = [w for w in row_words if c_min <= w['x0'] <= c_max]
                return ' '.join(w['text'] for w in sorted(cw, key=lambda w: (w['top'], w['x0'])))
            
            raw_rank = get_col_text(45, 98)
            app_id = get_col_text(98, 160)
            raw_name = get_col_text(160, 268)
            cat = get_col_text(268, 295)
            gender = get_col_text(295, 320)
            univ = get_col_text(340, 390)
            course = get_col_text(425, 468)
            pct = get_col_text(542, 582)
            remarks = get_col_text(735, 830)
            
            rank_num = current_expected_rank
            current_expected_rank += 1
            
            clean_name = clean_candidate_name(raw_name)
            year_val = clean_ocr_year(y['text'])
            
            # Determine programme
            course_lower = course.lower()
            if 'bba' in course_lower or 'tlua' in course_lower:
                prog = "Bachelor of Business Administration (BBA)"
            else:
                prog = "Bachelor of Commerce (B.Com)"
                
            bcu_candidates.append({
                "source_rank": rank_num,
                "raw_rank": raw_rank,
                "app_id": app_id,
                "raw_name": raw_name,
                "clean_name": clean_name,
                "category": cat,
                "gender": gender,
                "raw_univ": univ,
                "raw_year": y['text'],
                "year_of_completion": year_val,
                "raw_course": course,
                "programme": prog,
                "percentage": pct,
                "remarks": remarks,
                "page_number": page_idx + 1,
            })

print(f"Extracted {len(bcu_candidates)} BCU candidates (ranks 1 to {len(bcu_candidates)}):")
for c in bcu_candidates[:10]:
    print(f"Rank {c['source_rank']:2}: {c['clean_name']:25} | {c['programme']:30} | Year: {c['year_of_completion']} | App: {c['app_id']} | p.{c['page_number']}")
print("...")
for c in bcu_candidates[-5:]:
    print(f"Rank {c['source_rank']:2}: {c['clean_name']:25} | {c['programme']:30} | Year: {c['year_of_completion']} | App: {c['app_id']} | p.{c['page_number']}")
