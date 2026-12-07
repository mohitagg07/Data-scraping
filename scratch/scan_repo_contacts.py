import os
import glob
import pandas as pd
import re

ROOT = r"c:\Users\mohit\Desktop\BCU_BU_Research_Scraper"

print("=" * 80)
print("1. SCANNING REPO FOR CONTACT-BEARING CSV/EXCEL FILES")
print("=" * 80)

phone_sources = []

for root, dirs, files in os.walk(ROOT):
    # Skip .git, __pycache__, .gemini
    if any(p in root for p in [".git", "__pycache__", ".gemini", ".system_generated"]):
        continue
    for f in files:
        if f.endswith(".csv") or f.endswith(".xlsx"):
            fp = os.path.join(root, f)
            try:
                if f.endswith(".csv"):
                    # Read sample rows or full
                    df = pd.read_csv(fp, nrows=50, low_memory=False)
                else:
                    df = pd.read_excel(fp, nrows=50)
                
                cols = [str(c).lower() for c in df.columns]
                # Look for phone/mobile columns
                phone_cols = [c for c in cols if any(k in c for k in ["phone", "mobile", "contact_no", "cell"])]
                if phone_cols:
                    phone_sources.append((fp, phone_cols, len(df)))
            except Exception as e:
                pass

print(f"Found {len(phone_sources)} potential contact-bearing files:")
for fp, pcols, rcount in phone_sources:
    rel = os.path.relpath(fp, ROOT)
    print(f"  - {rel} | Columns: {pcols}")

print("\n" + "=" * 80)
print("2. CHECKING PYTHON SCRAPERS FOR MOBILE EXTRACTION LOGIC")
print("=" * 80)

py_files = glob.glob(os.path.join(ROOT, "*.py")) + glob.glob(os.path.join(ROOT, "*", "*.py"))
scraper_mobile_logic = []

for pf in py_files:
    try:
        with open(pf, "r", encoding="utf-8", errors="ignore") as f:
            code = f.read()
            # Search for mobile regex or extraction from pdf/html
            matches = re.findall(r"(?:mobile|phone|contact)\s*=\s*.*", code, re.IGNORECASE)
            pdf_phone = re.findall(r"(?:re\.search|re\.findall)\(r?['\"].*(?:[6-9]\d{9}|\+91|\bmobile\b).*", code, re.IGNORECASE)
            if pdf_phone:
                scraper_mobile_logic.append((os.path.relpath(pf, ROOT), pdf_phone[:3]))
    except Exception as e:
        pass

print(f"Python files with mobile extraction regex/logic ({len(scraper_mobile_logic)}):")
for rel, pats in scraper_mobile_logic:
    print(f"  - {rel}:")
    for p in pats:
        print(f"      {p.strip()[:100]}")
