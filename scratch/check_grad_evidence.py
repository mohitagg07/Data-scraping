import pdfplumber
import pypdf
from pathlib import Path

docs = [
    ("BCU Commerce", "output/pdfs/BCU_fb165d0e_M.Com_Merit_List_-_BCU_Students.pdf"),
    ("BU Economics", "output/pdfs/BU_6e748673_media_to_upload1788331589.pdf"),
    ("BU Mathematics", "output/pdfs/BU_6f02ee2e_media_to_upload1788180811.pdf"),
    ("BU Chemistry", "output/pdfs/BU_9d1526cf_media_to_upload1787824253.pdf"),
    ("BU Physics", "output/pdfs/BU_cd35c29b_media_to_upload1788158001.pdf"),
    ("BU PolSci", "output/pdfs/BU_88da13b6_media_to_upload1788178734.pdf"),
    ("BU M.Com", "output/pdfs/BU_ffdc9115_media_to_upload1788169939.pdf"),
    ("BU M.Com FA", "output/pdfs/BU_d651ae98_media_to_upload1788169869.pdf"),
]

for label, path_str in docs:
    p = Path(path_str)
    print(f"\n=== {label}: {p.name} ===")
    if not p.exists():
        print("Missing file")
        continue
    with pdfplumber.open(p) as pdf:
        first_page = pdf.pages[0]
        text = first_page.extract_text() or ""
        tables = first_page.extract_tables()
        if tables:
            print("Headers:", tables[0][0][:8])
            if len(tables[0]) > 1:
                print("Row 1:", tables[0][1][:8])
        else:
            lines = [l.strip() for l in text.split("\n") if l.strip()]
            print("First 5 lines:", lines[:5])
