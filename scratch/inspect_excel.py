import pandas as pd
import os

files = [
    r"C:\Users\mohit\Downloads\sample  Bang North university  2026.xlsx",
    r"C:\Users\mohit\Downloads\without contact bang north university 2026.xlsx",
    r"C:\Users\mohit\Downloads\sample bang central university 2026.xlsx",
    r"C:\Users\mohit\Downloads\without contact bang central degree 2026.xlsx"
]

for f in files:
    print("=" * 80)
    print("FILE:", os.path.basename(f))
    print("SIZE:", os.path.getsize(f), "bytes")
    xl = pd.ExcelFile(f)
    print("SHEETS:", xl.sheet_names)
    for s in xl.sheet_names:
        df = pd.read_excel(f, sheet_name=s)
        print(f"  Sheet: {s} | Shape: {df.shape}")
        print("  Columns:", list(df.columns))
        print("  Head (2 rows):")
        for idx, row in df.head(2).iterrows():
            print(f"    Row {idx}: {dict(row)}")
