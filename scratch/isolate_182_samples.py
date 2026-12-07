import pandas as pd
import os

df = pd.read_csv("clean_bachelors_master.csv")

# Filter for the 182 matched sample records
df_182 = df[df["mobile_match_status"] == "EXACT_SAMPLE_MATCH"].copy()

print(f"Total matched sample records: {len(df_182)}")
assert len(df_182) == 182

# Explicitly add governance / audit tags
df_182["contact_status"] = "UNVERIFIED_SOURCE_SAMPLE"
df_182["marketing_authorization"] = "NOT_AUTHORIZED_FOR_OUTREACH"
df_182["investigation_purpose"] = "MOBILE_SOURCE_PROVENANCE_AUDIT_ONLY"
df_182["legal_risk_warning"] = "Unconsented personal contact; telemarketing prohibited under DPDP Act 2023"

# Save to output/ and root
out_path_1 = os.path.join("output", "sample_182_mobile_investigation.csv")
out_path_2 = "sample_182_mobile_investigation.csv"

df_182.to_csv(out_path_1, index=False, encoding="utf-8-sig")
df_182.to_csv(out_path_2, index=False, encoding="utf-8-sig")

print(f"Successfully isolated 182 sample records to {out_path_1} and {out_path_2}")
