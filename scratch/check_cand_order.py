import pandas as pd
df_cand = pd.read_csv('output/v10_3/unique_student_candidates.csv')
for idx, r in df_cand.head(8).iterrows():
    print(r['canonical_candidate_id'], "|", r['full_name'], "|", r['courses_applied'])
