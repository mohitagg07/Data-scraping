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

for p in pairs:
    matching = [r for r in rows if r['full_name'] == p[0] and r['university'] == p[1]]
    for m in matching:
        print(f"{m['full_name']}: rec_id={m['student_record_id']}, cand_id={m['canonical_candidate_id']}, course={m['course']}")
