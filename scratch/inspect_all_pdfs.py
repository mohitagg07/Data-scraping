import pypdf
from pathlib import Path
import re

pdf_dir = Path("output/pdfs")
print(f"Total PDFs found: {len(list(pdf_dir.glob('*.pdf')))}")

for p in sorted(pdf_dir.glob("*.pdf")):
    try:
        reader = pypdf.PdfReader(str(p))
        num_pages = len(reader.pages)
        text = ""
        for page_idx in range(min(num_pages, 3)):
            text += (reader.pages[page_idx].extract_text() or "") + "\n"
        snippet = re.sub(r"\s+", " ", text[:250]).strip()
        print(f"{p.name} | Pages: {num_pages} | Snippet: {snippet[:120]}")
    except Exception as e:
        print(f"{p.name} | Error: {e}")
