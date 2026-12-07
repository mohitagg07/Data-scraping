import pypdf
from pathlib import Path
import re

pdf_files = [
    ("BU", "output/pdfs/BU_6e748673_media_to_upload1788331589.pdf", "Department of Economics"),
    ("BU", "output/pdfs/BU_88da13b6_media_to_upload1788178734.pdf", "Department of Political Science"),
    ("BU", "output/pdfs/BU_d651ae98_media_to_upload1788169869.pdf", "Final Merit List 1"),
    ("BU", "output/pdfs/BU_ffdc9115_media_to_upload1788169939.pdf", "Final Merit List 2"),
    ("BU", "output/pdfs/BU_9d1526cf_media_to_upload1787824253.pdf", "Department of Chemistry"),
    ("BU", "output/pdfs/BU_6f02ee2e_media_to_upload1788180811.pdf", "Department of Mathematics"),
    ("BU", "output/pdfs/BU_cd35c29b_media_to_upload1788158001.pdf", "Department of Physics"),
    ("BCU", "output/pdfs/BCU_fb165d0e_M.Com_Merit_List_-_BCU_Students.pdf", "Department of Commerce M.Com"),
    ("BCU", "output/pdfs/BCU_4a764d9b_M.Com__FT__-_Merit_List_-_BCU_Students.pdf", "Department of Commerce M.Com FT"),
    ("BCU", "output/pdfs/BCU_a2d2f4d9_M.Com__FA__Merit_List_-_BCU_Karnataka_Students.pdf", "Department of Commerce M.Com FA"),
]

for uni, fpath, title in pdf_files:
    p = Path(fpath)
    if not p.exists():
        print(f"Missing: {fpath}")
        continue
    reader = pypdf.PdfReader(str(p))
    print(f"\n==========================================")
    print(f"{uni} | {title} | {p.name} | {len(reader.pages)} pages")
    print(f"==========================================")
    sample_text = (reader.pages[0].extract_text() or "")[:400]
    print("Page 1 snippet:\n", sample_text)
