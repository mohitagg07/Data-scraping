import pdfplumber
import pypdf
import re

print("=== INSPECTING BU ECONOMICS ===")
with pdfplumber.open("output/pdfs/BU_6e748673_media_to_upload1788331589.pdf") as pdf:
    for page_idx in range(2):
        tables = pdf.pages[page_idx].extract_tables()
        print(f"Page {page_idx+1} tables extracted: {len(tables)}")
        if tables:
            for r in tables[0][:5]:
                print(r)

print("\n=== INSPECTING BU POLSCI ===")
with pdfplumber.open("output/pdfs/BU_88da13b6_media_to_upload1788178734.pdf") as pdf:
    for page_idx in range(2):
        tables = pdf.pages[page_idx].extract_tables()
        print(f"Page {page_idx+1} tables extracted: {len(tables)}")
        if tables:
            for r in tables[0][:5]:
                print(r)
