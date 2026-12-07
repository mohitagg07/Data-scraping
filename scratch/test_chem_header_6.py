import pdfplumber

pdf_chem = 'output/pdfs/BU_9d1526cf_media_to_upload1787824253.pdf'

active_indices = None
chem_accepted = []

with pdfplumber.open(pdf_chem) as pdf:
    for pidx, page in enumerate(pdf.pages):
        tables = page.extract_tables()
        for t in tables:
            if not t:
                continue
            header_row = None
            data_start = 0
            # Check up to 5 rows for header row
            for row_idx, r in enumerate(t[:6]):
                if r and any("Candidate" in str(cell) for cell in r if cell):
                    header_row = r
                    data_start = row_idx + 1
                    break
            
            if header_row:
                name_idx, year_idx, rank_idx, app_idx, marks_idx, pct_idx = None, None, None, None, None, None
                for c_idx, h in enumerate(header_row):
                    if not h:
                        continue
                    hc = h.replace("\n", " ")
                    if "Candidate Name" in hc or "Candidate" in hc:
                        name_idx = c_idx
                    elif "Year of" in hc and "Passing" in hc:
                        year_idx = c_idx
                    elif "Rank" in hc:
                        rank_idx = c_idx
                    elif "Application" in hc:
                        app_idx = c_idx
                    elif "B.Sc marks" in hc:
                        marks_idx = c_idx
                    elif "% UG" in hc:
                        pct_idx = c_idx
                active_indices = (name_idx, year_idx, rank_idx, app_idx, marks_idx, pct_idx)
                print(f"Page {pidx+1}: Found new header at row {data_start-1}, name_idx={name_idx}, year_idx={year_idx}")

            if not active_indices or active_indices[0] is None:
                continue
                
            name_idx, year_idx, rank_idx, app_idx, marks_idx, pct_idx = active_indices
            
            for r in t[data_start:]:
                if not r or len(r) <= max(name_idx, year_idx or 0):
                    continue
                raw_name = r[name_idx]
                if not raw_name or not raw_name.strip():
                    continue
                name_clean = raw_name.replace("\n", " ").strip()
                if any(b in name_clean.lower() for b in ["college", "university", "department", "catg", "sl. no", "candidate name", "rank no"]):
                    continue
                chem_accepted.append((pidx+1, name_clean))

print(f"Total extracted: {len(chem_accepted)}")
for p, n in chem_accepted:
    if p in [12, 13, 14]:
        print(f"  p.{p}: {n}")
