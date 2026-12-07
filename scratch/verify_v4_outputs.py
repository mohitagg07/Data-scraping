import pandas as pd
import os

out_dir = 'output/undergraduate_v4'
print('=== Checking deliverables in output/undergraduate_v4 ===')
for f in os.listdir(out_dir):
    p = os.path.join(out_dir, f)
    if f.endswith('.csv'):
        df = pd.read_csv(p)
        print(f'{f:35}: {df.shape[0]:4} rows, {df.shape[1]:2} cols')
    elif f.endswith('.md'):
        with open(p, 'r', encoding='utf-8') as fh:
            lines = fh.readlines()
        print(f'{f:35}: {len(lines):4} lines')

print('\n=== QA Report Summary ===')
df_qa = pd.read_csv(os.path.join(out_dir, 'row_level_qa_report.csv'))
print('Total rows:', len(df_qa))
print('Overall verdicts:', df_qa['overall_qa_verdict'].value_counts().to_dict())
for col in df_qa.columns:
    if col.startswith('rule_'):
        print(f'{col:35}: {df_qa[col].value_counts().to_dict()}')

print('\n=== Navya L Evidence ===')
df_pub = pd.read_csv(os.path.join(out_dir, 'public_undergraduate_records.csv'))
navya = df_pub[df_pub['full_name'] == 'Navya L']
for _, r in navya.iterrows():
    print('Evidence:', r['academic_evidence'])
    print('Source URL:', r['academic_source_url'])

print('\n=== Potential Duplicate Identities ===')
dups = df_pub[df_pub['identity_collision_status'] != 'UNIQUE_RECORD_IDENTITY']
print('Flagged rows:', len(dups))
for name in dups['full_name'].unique():
    sub = dups[dups['full_name'] == name]
    print(f"  {name}: {len(sub)} occurrences across:")
    for _, r in sub.iterrows():
        print(f"    - {r['source_department_or_campus']} (Rank {r['source_rank']})")

print('\n=== Unresolved Records ===')
df_unres = pd.read_csv(os.path.join(out_dir, 'unresolved_records.csv'))
print('Total unresolved:', len(df_unres))
print(df_unres[['raw_name', 'source_document', 'detected_issue']].head(10).to_string())

print('\n=== Quality Report ===')
df_q = pd.read_csv(os.path.join(out_dir, 'quality_report.csv'))
print(df_q.to_string())
