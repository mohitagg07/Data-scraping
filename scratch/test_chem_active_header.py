import pdfplumber
import re

pdf_chem = 'output/pdfs/BU_9d1526cf_media_to_upload1787824253.pdf'

active_indices = None
chem_records = []

with pdfplumber.open(pdf_chem) as pdf:
    for pidx, page in enumerate(pdf.pages):
        tables = page.extract_tables()
        for t in tables:
            if not t:
                continue
            # Check if this table has a header row
            header_row = None
            data_start = 0
            for r_idx, r in enumerate(t[:3]):
                if r and any("Candidate" in str(cell) for cell in r if cell):
                    header_row = r
                    data_start = r_idx + 1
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
            
            if not active_indices or active_indices[0] is None:
                continue
                
            name_idx, year_idx, rank_idx, app_idx, marks_idx, pct_idx = active_indices
            
            for r in t[data_start:]:
                if not r or len(r) <= max(name_idx, year_idx or 0):
                    continue
                raw_name = r[name_idx]
                raw_year = r[year_idx] if year_idx is not None and len(r) > year_idx else ""
                raw_rank = r[rank_idx] if rank_idx is not None and len(r) > rank_idx else ""
                
                if not raw_name or not raw_name.strip():
                    continue
                name_clean = raw_name.replace("\n", " ").strip()
                if any(b in name_clean for b in ["College", "University", "Department", "Catg", "3A", "2A", "Cat-1", "SC", "ST", "GM", "Sl. No", "Candidate Name"]):
                    continue
                
                # Check year
                year_val = int(raw_year.strip()) if raw_year and raw_year.strip().isdigit() else 2026
                chem_records.append({
                    "name": name_clean,
                    "rank": raw_rank,
                    "year": year_val,
                    "page": pidx + 1
                })

print(f"Total BU Chemistry records with active header retention: {len(chem_records)}")
for r in chem_records[:5]:
    print(" ", r)
print("...")
for r in chem_records[-5:]:
    print(" ", r)
