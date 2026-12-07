import pdfplumber
from pathlib import Path

PDF_DIR = Path('output/pdfs')

pdfs = [
    ("BCU Commerce", "BCU_fb165d0e_M.Com_Merit_List_-_BCU_Students.pdf"),
    ("BU Chemistry", "BU_9d1526cf_media_to_upload1787824253.pdf"),
    ("BU Mathematics", "BU_6f02ee2e_media_to_upload1788180811.pdf"),
    ("BU Physics", "BU_cd35c29b_media_to_upload1788158001.pdf"),
    ("BU Economics", "BU_6e748673_media_to_upload1788331589.pdf"),
    ("BU Political Science", "BU_88da13b6_media_to_upload1788178734.pdf"),
    ("BU M.Com", "BU_ffdc9115_media_to_upload1788169939.pdf"),
    ("BU M.Com FA", "BU_d651ae98_media_to_upload1788169869.pdf"),
]

for label, fname in pdfs:
    p = PDF_DIR / fname
    if not p.exists():
        print(f"{label}: FILE NOT FOUND ({fname})")
        continue
    with pdfplumber.open(p) as pdf:
        total_pages = len(pdf.pages)
        raw_table_rows = 0
        for page in pdf.pages:
            tables = page.extract_tables()
            for t in tables:
                for r in t:
                    if r and any(r):
                        # check if first column or second column is a digit
                        c0 = str(r[0] or "").strip()
                        c1 = str(r[1] or "").strip() if len(r) > 1 else ""
                        if c0.isdigit() or c1.isdigit():
                            raw_table_rows += 1
        print(f"{label:22s} | Pages: {total_pages:2d} | Raw Data Rows: {raw_table_rows}")
