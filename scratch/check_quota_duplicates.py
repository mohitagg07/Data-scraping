import pdfplumber

pdf_chem = 'output/pdfs/BU_9d1526cf_media_to_upload1787824253.pdf'

# Get names from Section 1 (p.1-3) and Section 2 (p.4-9)
with pdfplumber.open(pdf_chem) as pdf:
    sec1_names = set()
    sec2_names = set()
    for pidx in range(3):
        for t in pdf.pages[pidx].extract_tables():
            for r in t[1:]:
                if r and len(r) > 4 and r[4]:
                    sec1_names.add(r[4].replace('\n', ' ').strip().lower())
    for pidx in range(3, 9):
        for t in pdf.pages[pidx].extract_tables():
            for r in t[1:]:
                if r and len(r) > 4 and r[4]:
                    sec2_names.add(r[4].replace('\n', ' ').strip().lower())

    print(f"Sec 1 names: {len(sec1_names)}")
    print(f"Sec 2 names: {len(sec2_names)}")

    for pidx in range(9, 14):
        p = pdf.pages[pidx]
        print(f"\n--- Page {pidx+1} Quota Table ---")
        for t in p.extract_tables():
            for r in t:
                # find name cell
                for cell in r:
                    if cell and any(c.isalpha() for c in str(cell)) and not any(k in str(cell).lower() for k in ['bangalore', 'chemistry', 'merit', 'quota', 'rank', 'dept', 'appl', 'total']):
                        c_clean = str(cell).replace('\n', ' ').strip().lower()
                        in_s1 = c_clean in sec1_names
                        in_s2 = c_clean in sec2_names
                        if in_s1 or in_s2:
                            print(f"  Quota candidate '{cell}': In Sec 1? {in_s1}, In Sec 2? {in_s2}")
                        break
