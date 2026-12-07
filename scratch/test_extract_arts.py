import pdfplumber
import pypdf
import re
from pathlib import Path
from collections import Counter

def extract_all():
    print("=== TESTING COMPLETE ACADEMIC ROSTER EXTRACTION ===")
    
    # 1. BU Economics
    econ_path = Path("output/pdfs/BU_6e748673_media_to_upload1788331589.pdf")
    econ_records = []
    if econ_path.exists():
        with pdfplumber.open(econ_path) as pdf:
            for page_idx, page in enumerate(pdf.pages):
                tables = page.extract_tables()
                if not tables:
                    continue
                for row in tables[0]:
                    if not row or len(row) < 12:
                        continue
                    rank = str(row[0] or "").strip()
                    if not rank.isdigit():
                        continue
                    app_no = str(row[1] or "").strip()
                    name = str(row[2] or "").strip()
                    year_str = str(row[10] or "").strip()
                    uni_str = str(row[11] or "").strip()
                    
                    # Clean name
                    name = re.sub(r"\s+", " ", name).title().strip()
                    
                    year = None
                    m = re.search(r"\b(202[0-9])\b", year_str)
                    if m:
                        year = int(m.group(1))
                    
                    if "BU" in uni_str.upper() and year in [2025, 2026] and len(name) > 2:
                        econ_records.append({
                            "name": name,
                            "university": "Bangalore University (BU)",
                            "course": "Bachelor of Arts (B.A. Economics)",
                            "year": year,
                            "rank": rank,
                            "app_no": app_no,
                            "source_doc": econ_path.name,
                            "page": page_idx + 1
                        })
    print(f"BU Economics (2025-2026): {len(econ_records)}")
    
    # 2. BU Political Science
    pol_path = Path("output/pdfs/BU_88da13b6_media_to_upload1788178734.pdf")
    pol_records = []
    if pol_path.exists():
        with pdfplumber.open(pol_path) as pdf:
            for page_idx, page in enumerate(pdf.pages):
                tables = page.extract_tables()
                if not tables:
                    continue
                for t in tables:
                    for row in t:
                        if not row or len(row) < 3:
                            continue
                        sl = str(row[0] or "").strip()
                        if not sl.isdigit():
                            continue
                        app_no = str(row[1] or "").strip()
                        name = str(row[2] or "").strip()
                        name = re.sub(r"\s+", " ", name).title().strip()
                        
                        # Find university and percentage
                        row_text = " ".join([str(c or "") for c in row])
                        if "BUB" in row_text or "BU" in row_text:
                            pol_records.append({
                                "name": name,
                                "university": "Bangalore University (BU)",
                                "course": "Bachelor of Arts (B.A. Political Science)",
                                "year": 2026, # 2026-27 PG admission cycle BUB graduates
                                "rank": sl,
                                "app_no": app_no,
                                "source_doc": pol_path.name,
                                "page": page_idx + 1
                            })
    print(f"BU Political Science (2025-2026): {len(pol_records)}")

extract_all()
