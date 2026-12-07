import csv

with open('output/v10_3/final_academic_records.csv', encoding='utf-8-sig') as f:
    rows = list(csv.DictReader(f))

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
    statuses = [m['graduation_year_status'] for m in matching]
    print(f"{name:15}: count={len(matching)}, statuses={statuses}")
