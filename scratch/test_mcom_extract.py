import pdfplumber
import pypdf
import re
from pathlib import Path
from collections import Counter

def test_full_extract():
    records = []
    
    # 1. BU M.Com Final Merit List (233 rows)
    p_mcom = Path("output/pdfs/BU_ffdc9115_media_to_upload1788169939.pdf")
    if p_mcom.exists():
        with pdfplumber.open(p_mcom) as pdf:
            for page_idx, page in enumerate(pdf.pages):
                tables = page.extract_tables()
                for t in tables:
                    for row in t:
                        if not row or len(row) < 5:
                            continue
                        sl = str(row[0] or "").strip()
                        if not sl.isdigit():
                            continue
                        rank = str(row[1] or "").strip()
                        app_id = str(row[2] or "").strip()
                        name = str(row[3] or "").strip()
                        name = re.sub(r"\s+", " ", name).title().strip()
                        
                        row_txt = " ".join(str(c or "") for c in row)
                        if "BU" in row_txt and len(name) > 2 and "candidate" not in name.lower():
                            records.append({
                                "full_name": name,
                                "university": "Bangalore University (BU)",
                                "course": "Bachelor of Commerce (B.Com)",
                                "graduation_year": 2026,
                                "source_document": p_mcom.name,
                                "source_page": page_idx + 1,
                                "app_id": app_id,
                                "rank": rank,
                            })
                            
    print(f"Total BU M.Com records: {len(records)}")

test_full_extract()
