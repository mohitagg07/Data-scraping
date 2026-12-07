import pandas as pd

df_grad = pd.read_csv('output/v10_1/graduation_evidence_audit.csv')
confirmed = df_grad[df_grad['graduation_confirmed_by_source_cell'].astype(str) == 'True']
unconfirmed = df_grad[df_grad['graduation_confirmed_by_source_cell'].astype(str) == 'False']

print("Confirmed count:", len(confirmed))
print("Confirmed years:\n", confirmed['assigned_graduation_year'].value_counts())
print("\nConfirmed by doc and year:")
print(pd.crosstab(confirmed['source_document'], confirmed['assigned_graduation_year']))

print("\nUnconfirmed count:", len(unconfirmed))
print("Unconfirmed by doc:")
print(unconfirmed['source_document'].value_counts())
