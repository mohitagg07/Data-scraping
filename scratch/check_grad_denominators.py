import csv

with open('output/v10_3/final_academic_records.csv', encoding='utf-8-sig') as f:
    rows = list(csv.DictReader(f))

print(f"Total academic rows: {len(rows)}")

# Breakdown of 546 academic rows
row_2025 = sum(1 for r in rows if r['graduation_year_status'] == 'CONFIRMED_2025')
row_2026 = sum(1 for r in rows if r['graduation_year_status'] == 'CONFIRMED_2026')
row_unconf = sum(1 for r in rows if r['graduation_year_status'] == 'MERIT_ELIGIBLE_YEAR_UNCONFIRMED')
print(f"Academic rows breakdown: 2025={row_2025}, 2026={row_2026}, unconfirmed={row_unconf}, sum={row_2025+row_2026+row_unconf}")

# Check which multi-program records belong to which status
pairs = [
    ('Megha', 'Bangalore University (BU)'),
    ('Kashinath', 'Bangalore University (BU)'),
    ('Dhanush P', 'Bangalore University (BU)'),
    ('Jagruthi G K', 'Bangalore University (BU)'),
    ('Kavya K N', 'Bangalore University (BU)'),
    ('Vishrutha G', 'Bangalore University (BU)')
]

for name, uni in pairs:
    matching = [r for r in rows if r['full_name'] == name and r['university'] == uni]
    print(f"Candidate: {name:15} | count={len(matching)} | status={matching[0]['graduation_year_status']}")
