import pdfplumber
import re

pdf_path = 'output/pdfs/BCU_fb165d0e_M.Com_Merit_List_-_BCU_Students.pdf'

def clean_name(s: str) -> str:
    s = s.replace("l'h", "Th").replace("llar", "Har").replace("l'", "").replace("'", "")
    s = re.sub(r'\s+', ' ', s).strip()
    # Normalize initials like 'Navya.L' -> 'Navya L'
    s = re.sub(r'\.([A-Za-z])', r' \1', s)
    s = re.sub(r'([A-Za-z])\.', r'\1', s)
    # Fix 'N iveditha' -> 'Niveditha'
    s = re.sub(r'\bN iveditha\b', 'Niveditha', s, flags=re.IGNORECASE)
    # Fix 'Ini Priyadarsh' or 'Priyadarsh ini' -> 'Priyadarshini'
    s = re.sub(r'\bPriyadarsh ini\b', 'Priyadarshini', s, flags=re.IGNORECASE)
    s = re.sub(r'\bini Priyadarsh\b', 'Priyadarshini', s, flags=re.IGNORECASE)
    # Fix 'Ahhinava' -> 'Abhinava'
    s = re.sub(r'\bAhhinava\b', 'Abhinava', s, flags=re.IGNORECASE)
    # Fix 'Ilhoomika' -> 'Bhoomika'
    s = re.sub(r'\bIlhoomika\b', 'Bhoomika', s, flags=re.IGNORECASE)
    # Fix 'Ilhargavi' -> 'Bhargavi'
    s = re.sub(r'\bIlhargavi\b', 'Bhargavi', s, flags=re.IGNORECASE)
    # Fix 'Kavva' -> 'Kavya'
    s = re.sub(r'\bKavva\b', 'Kavya', s, flags=re.IGNORECASE)
    # Fix 'Maniunath' -> 'Manjunath'
    s = re.sub(r'\bManiunath\b', 'Manjunath', s, flags=re.IGNORECASE)
    # Title-case words, keep initials uppercase
    words = s.split()
    res = []
    for w in words:
        if len(w) == 1:
            res.append(w.upper())
        elif len(w) == 2 and w.isupper():
            res.append(w)
        else:
            res.append(w.capitalize())
    return ' '.join(res)

all_79 = []
rank_counter = 1

with pdfplumber.open(pdf_path) as pdf:
    for page_idx, page in enumerate(pdf.pages):
        words = page.extract_words()
        cutoff = 230 if page_idx == 0 else 165
        page_words = [w for w in words if w['top'] >= cutoff and w['top'] < 535]
        years = sorted([w for w in page_words if 390 <= w['x0'] <= 425 and any(c.isdigit() for c in w['text'])], key=lambda w: w['top'])
        
        bounds = [cutoff]
        for i in range(len(years) - 1):
            bounds.append((years[i]['top'] + years[i+1]['top']) / 2.0)
        bounds.append(535.0)
        
        for i in range(len(years)):
            top_lim = bounds[i]
            bot_lim = bounds[i+1]
            row_words = [w for w in page_words if top_lim <= w['top'] < bot_lim]
            
            # Name
            name_words = [w for w in row_words if 160 <= w['x0'] <= 268]
            lines = []
            for nw in sorted(name_words, key=lambda w: (w['top'], w['x0'])):
                if not lines or abs(nw['top'] - lines[-1][0]['top']) > 5:
                    lines.append([nw])
                else:
                    lines[-1].append(nw)
            name_parts = []
            for l in lines:
                name_parts.append(' '.join(w['text'] for w in sorted(l, key=lambda w: w['x0'])))
            raw_name = ' '.join(name_parts)
            c_name = clean_name(raw_name)
            
            # Course
            course_words = [w for w in row_words if 425 <= w['x0'] <= 468]
            raw_course = ' '.join(w['text'] for w in sorted(course_words, key=lambda w: (w['top'], w['x0'])))
            course_lower = raw_course.lower()
            if 'bba' in course_lower or 'tlua' in course_lower:
                prog = "Bachelor of Business Administration (BBA)"
            else:
                prog = "Bachelor of Commerce (B.Com)"
                
            # Year
            y_text = years[i]['text'].replace(')', '2').replace('(', '2')
            digits = re.findall(r'\d+', y_text)
            d = ''.join(digits)
            if len(d) == 4:
                if d.startswith(('10', '70')):
                    year = int('20' + d[2:])
                elif d == '2076':
                    year = 2026
                else:
                    year = int(d)
            else:
                year = 2026
                
            # App ID
            app_words = [w for w in row_words if 98 <= w['x0'] <= 160]
            raw_app = ''.join(re.findall(r'\d+', ' '.join(w['text'] for w in app_words)))
            
            all_79.append({
                "rank": rank_counter,
                "raw_name": raw_name,
                "clean_name": c_name,
                "app_id": raw_app,
                "raw_course": raw_course,
                "programme": prog,
                "year": year,
                "page": page_idx + 1,
            })
            rank_counter += 1

print(f"Total extracted: {len(all_79)}")
for r in all_79:
    print(f"Rank {r['rank']:2} | {r['clean_name']:25} | {r['programme']:35} | {r['year']} | App: {r['app_id']:8} | p.{r['page']}")
