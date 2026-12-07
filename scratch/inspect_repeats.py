import pandas as pd

df_comb = pd.read_csv('output/v10_1/corrected_combined_contacts.csv')
target_names = ['Bindu C', 'Dhanush P', 'Jagruthi G K', 'Kashinath', 'Keerthana R', 'Megha', 'Rakshitha K', 'Ramya N']
subset = df_comb[df_comb['full_name'].isin(target_names)]

for idx, r in subset.iterrows():
    name = r['full_name']
    course = r['course']
    doc = r['source_document']
    page = r['source_page']
    print(f"Row {idx:3d}: Name={name:12s} | Course={course} | Page={page} | Doc={doc}")
