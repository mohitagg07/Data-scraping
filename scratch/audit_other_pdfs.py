import pandas as pd
from pathlib import Path
import pdfplumber
import re

PDF_DIR = Path('output/pdfs')

def audit_pdf_extraction(pdf_name, uni_filter, year_filter=None):
    pdf_path = PDF_DIR / pdf_name
    raw_rows = 0
    filtered_rows = 0
    rejected_rows = 0
    names = []
    
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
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
                    raw_rows += 1
                    row_txt = " ".join(str(c or "") for c in row)
                    
                    # Check university match
                    if uni_filter in row_txt.upper():
                        # If year filter applicable
                        if year_filter:
                            m = re.search(r"\b(202[0-9])\b", row_txt)
                            yr = int(m.group(1)) if m else None
                            if yr in year_filter:
                                filtered_rows += 1
                                names.append(str(row[2] or "").strip())
                            else:
                                rejected_rows += 1
                        else:
                            filtered_rows += 1
                            names.append(str(row[2] or "").strip())
                    else:
                        rejected_rows += 1
                        
    return {
        "pdf": pdf_name,
        "raw_source_rows": raw_rows,
        "filtered_rows": filtered_rows,
        "rejected_rows": rejected_rows,
        "unique_names": len(set(names)),
        "names_count": len(names)
    }

print("Economics:", audit_pdf_extraction('BU_6e748673_media_to_upload1788331589.pdf', 'BU', [2025, 2026]))
print("Political Science:", audit_pdf_extraction('BU_88da13b6_media_to_upload1788178734.pdf', 'BU'))
print("M.Com:", audit_pdf_extraction('BU_ffdc9115_media_to_upload1788169939.pdf', 'BU'))
print("M.Com FA:", audit_pdf_extraction('BU_d651ae98_media_to_upload1788169869.pdf', 'BU'))
