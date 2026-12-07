import pdfplumber

pdf_chem = 'output/pdfs/BU_9d1526cf_media_to_upload1787824253.pdf'

active_indices = None
chem_accepted = []
chem_unresolved = []

with pdfplumber.open(pdf_chem) as pdf:
    for pidx, page in enumerate(pdf.pages):
        tables = page.extract_tables()
        for t in tables:
            if not t:
                continue
            header_row = None
            data_start = 0
            for r_idx, r in enumerate(t[:3]):
                if r and any("Candidate" in str(cell) for cell in r if cell):
                    header_row = r
                    data_start = r_idx + 1
                    break
            
            if header_row:
                name_idx, year_idx, rank_idx, app_idx, marks_idx, pct_idx, rem_idx = None, None, None, None, None, None, None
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
                    elif "Remarks" in hc or "Reservati" in hc:
                        rem_idx = c_idx
                active_indices = (name_idx, year_idx, rank_idx, app_idx, marks_idx, pct_idx, rem_idx)
            
            if not active_indices or active_indices[0] is None:
                continue
                
            name_idx, year_idx, rank_idx, app_idx, marks_idx, pct_idx, rem_idx = active_indices
            
            for r in t[data_start:]:
                if not r or len(r) <= max(name_idx, year_idx or 0):
                    continue
                raw_name = r[name_idx]
                raw_year = r[year_idx] if year_idx is not None and len(r) > year_idx else ""
                raw_rank = r[rank_idx] if rank_idx is not None and len(r) > rank_idx else ""
                raw_marks = r[marks_idx] if marks_idx is not None and len(r) > marks_idx else ""
                raw_pct = r[pct_idx] if pct_idx is not None and len(r) > pct_idx else ""
                raw_rem = r[rem_idx] if rem_idx is not None and len(r) > rem_idx else ""
                
                if not raw_name or not raw_name.strip():
                    continue
                name_clean = raw_name.replace("\n", " ").strip()
                if any(b in name_clean for b in ["College", "University", "Department", "Catg", "3A", "2A", "Cat-1", "SC", "ST", "GM", "Sl. No", "Candidate Name"]):
                    continue
                
                if "Hard copy not" in str(raw_rem) or not raw_marks or not raw_pct or raw_pct == "0.00":
                    chem_unresolved.append({
                        "name": name_clean,
                        "issue": "Hard copy not submitted / empty B.Sc marks",
                        "page": pidx + 1
                    })
                    continue
                    
                year_val = int(raw_year.strip()) if raw_year and raw_year.strip().isdigit() else 2026
                chem_accepted.append({
                    "name": name_clean,
                    "rank": raw_rank,
                    "year": year_val,
                    "marks": f"{raw_marks}/{raw_pct}%",
                    "page": pidx + 1
                })

print(f"BU Chem Accepted: {len(chem_accepted)}, Unresolved: {len(chem_unresolved)}")
print("First 3 accepted:")
for r in chem_accepted[:3]:
    print(" ", r)
print("First 3 unresolved:")
for r in chem_unresolved[:3]:
    print(" ", r)
