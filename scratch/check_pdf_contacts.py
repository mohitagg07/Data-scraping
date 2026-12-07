import pypdf
from pathlib import Path
import re

pdf_dir = Path("output/pdfs")

EMAIL_RE = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")
PHONE_RE = re.compile(r"(?:\+91[-\s]?)?[6-9]\d{9}")

print("=== CHECKING FOR CONTACTS IN ALL 51 PDFS ===")
contacts_found = {}

for p in sorted(pdf_dir.glob("*.pdf")):
    try:
        reader = pypdf.PdfReader(str(p))
        total_text = ""
        for page_idx, page in enumerate(reader.pages):
            txt = page.extract_text() or ""
            total_text += txt
            
            emails = EMAIL_RE.findall(txt)
            # Filter out generic university domain emails like reg@bangaloreuniversity.ac.in
            student_emails = [e for e in emails if not any(x in e.lower() for x in ['bangaloreuniversity', 'karnataka.gov.in', 'bcu.ac.in', 'inhawk', 'nic.in'])]
            
            phones = PHONE_RE.findall(txt)
            # Filter out known university switchboards
            filtered_phones = [ph for ph in phones if ph not in ['08023214000', '08022961016', '23214000', '22961016']]
            
            if emails or phones:
                if p.name not in contacts_found:
                    contacts_found[p.name] = {"emails": set(), "phones": set(), "sample_text": txt[:300]}
                contacts_found[p.name]["emails"].update(emails)
                contacts_found[p.name]["phones"].update(phones)
                
    except Exception as e:
        pass

print(f"PDFs with contacts detected: {len(contacts_found)}")
for fname, data in contacts_found.items():
    print(f"\n--- {fname} ---")
    print(f"Emails found ({len(data['emails'])}): {list(data['emails'])[:5]}")
    print(f"Phones found ({len(data['phones'])}): {list(data['phones'])[:5]}")
