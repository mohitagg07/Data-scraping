import pandas as pd

df = pd.read_csv('output/undergraduate_v2/public_undergraduate_records.csv')
bu_df = df[df['university'].str.contains('Bangalore University')]
print(f"Total BU records in v2: {len(bu_df)}")
single_token_bu = bu_df[bu_df['full_name'].str.split().str.len() == 1]
print(f"Single-token names in BU: {len(single_token_bu)}")
for n in single_token_bu['full_name'].head(15):
    print("  ", n)
