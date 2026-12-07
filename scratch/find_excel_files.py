import os

targets = [
    'sample bang north university 2026.xlsx',
    'without contact bang north university 2026.xlsx',
    'sample bang central university 2026.xlsx',
    'without contact bang central degree 2026.xlsx'
]

search_roots = [
    r'C:\Users\mohit\Desktop',
    r'C:\Users\mohit\Downloads',
    r'C:\Users\mohit\Documents',
    r'C:\Users\mohit'
]

found = []
all_xlsx = []

for sroot in search_roots:
    print(f"Scanning {sroot}...")
    for dirpath, dirnames, filenames in os.walk(sroot):
        # Skip heavy system / cache dirs
        if any(skip in dirpath for skip in ['AppData', '.git', 'node_modules', '.cache', 'venv', '.gemini']):
            continue
        for f in filenames:
            fl = f.lower()
            if fl.endswith('.xlsx') or fl.endswith('.csv'):
                all_xlsx.append(os.path.join(dirpath, f))
                for t in targets:
                    if t in fl or fl in t or ('north' in fl and '2026' in fl) or ('central' in fl and '2026' in fl):
                        found.append(os.path.join(dirpath, f))

print("TARGETS FOUND:")
for f in set(found):
    print("  ->", f)

print(f"\nTotal xlsx/csv found in user profile: {len(all_xlsx)}")
if not found:
    print("\nRecent 30 xlsx/csv files found:")
    for f in all_xlsx[:30]:
        print("  -", f)
