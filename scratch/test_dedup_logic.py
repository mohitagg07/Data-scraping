import csv

with open('output/v10_3/final_academic_records.csv', encoding='utf-8-sig') as f:
    academic_records = list(csv.DictReader(f))

CONFIRMED_MULTI_PROGRAM_PAIRS = [
    ("Megha", "Bangalore University (BU)", "CAND-BU-0001"),
    ("Kashinath", "Bangalore University (BU)", "CAND-BU-0002"),
    ("Dhanush P", "Bangalore University (BU)", "CAND-BU-0003"),
    ("Jagruthi G K", "Bangalore University (BU)", "CAND-BU-0004"),
    ("Kavya K N", "Bangalore University (BU)", "CAND-BU-0005"),
    ("Vishrutha G", "Bangalore University (BU)", "CAND-BU-0006"),
]

# Separate multi-program records
multi_prog_recs = {}
for name, uni, cid in CONFIRMED_MULTI_PROGRAM_PAIRS:
    multi_prog_recs[(name, uni)] = [r for r in academic_records if r['full_name'] == name and r['university'] == uni]

print("Multi-program groups:")
for (name, uni), recs in multi_prog_recs.items():
    print(f"  {name}: {len(recs)} records")

# Collect single records
single_records = [r for r in academic_records if (r['full_name'], r['university']) not in multi_prog_recs]
print(f"Single records count: {len(single_records)}")

bcu_singles = [r for r in single_records if "BCU" in r['university']]
bu_singles = [r for r in single_records if "BU" in r['university']]
print(f"BCU singles: {len(bcu_singles)}")
print(f"BU singles: {len(bu_singles)}")
print(f"Total singles: {len(bcu_singles) + len(bu_singles)}")
print(f"Total candidates: {len(CONFIRMED_MULTI_PROGRAM_PAIRS) + len(bcu_singles) + len(bu_singles)}")
