import pdfplumber
from pathlib import Path

PDF_DIR = Path('output/pdfs')

def inspect_pdf_rows(pdf_name, page_num, search_names):
    pdf_path = PDF_DIR / pdf_name
    if not pdf_path.exists():
        print(f"File not found: {pdf_path}")
        return
    with pdfplumber.open(pdf_path) as pdf:
        if page_num > len(pdf.pages):
            print(f"Page {page_num} out of bounds")
            return
        page = pdf.pages[page_num - 1]
        tables = page.extract_tables()
        print(f"\n--- {pdf_name} (Page {page_num}) ---")
        for t in tables:
            for r in t:
                row_str = " | ".join(str(c or "").strip() for c in r)
                for s in search_names:
                    if s.lower() in row_str.lower():
                        print(f"Found [{s}]: {row_str}")

# 1. Economics: Megha (page 1), Kashinath (page 2)
inspect_pdf_rows('BU_6e748673_media_to_upload1788331589.pdf', 1, ['Megha'])
inspect_pdf_rows('BU_6e748673_media_to_upload1788331589.pdf', 2, ['Kashinath'])

# 2. Commerce M.Com: Keerthana R (pages 3, 5), Rakshitha K (pages 4, 6), Ramya N (pages 6, 10)
inspect_pdf_rows('BU_ffdc9115_media_to_upload1788169939.pdf', 3, ['Keerthana'])
inspect_pdf_rows('BU_ffdc9115_media_to_upload1788169939.pdf', 5, ['Keerthana'])
inspect_pdf_rows('BU_ffdc9115_media_to_upload1788169939.pdf', 4, ['Rakshitha'])
inspect_pdf_rows('BU_ffdc9115_media_to_upload1788169939.pdf', 6, ['Rakshitha'])
inspect_pdf_rows('BU_ffdc9115_media_to_upload1788169939.pdf', 6, ['Ramya'])
inspect_pdf_rows('BU_ffdc9115_media_to_upload1788169939.pdf', 10, ['Ramya'])

# 3. Science: Chemistry (Bindu C page 2), Math (Bindu C page 1, Dhanush P page 1, Jagruthi G K page 2), Physics (Dhanush P page 1, Jagruthi G K page 1)
inspect_pdf_rows('BU_9d1526cf_media_to_upload1787824253.pdf', 2, ['Bindu'])
inspect_pdf_rows('BU_6f02ee2e_media_to_upload1788180811.pdf', 1, ['Bindu', 'Dhanush'])
inspect_pdf_rows('BU_6f02ee2e_media_to_upload1788180811.pdf', 2, ['Jagruthi'])
inspect_pdf_rows('BU_cd35c29b_media_to_upload1788158001.pdf', 1, ['Dhanush', 'Jagruthi'])
