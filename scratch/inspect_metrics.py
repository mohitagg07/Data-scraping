import pandas as pd

df = pd.read_csv("clean_bachelors_master.csv")

print("=== BY UNIVERSITY BREAKDOWN ===")
print(pd.crosstab(df["university"], df["email_classification"], margins=True))

print("\n=== SUSPICIOUS DOMAINS LIST ===")
susp = df[df["email_classification"] == "SUSPICIOUS_DOMAIN"]["normalized_email"].apply(
    lambda x: x.split("@")[1] if "@" in str(x) else "none"
)
print(susp.value_counts())

print("\n=== ROLE-BASED EMAILS SAMPLE ===")
role = df[df["email_classification"] == "GENERIC_ROLE_BASED"]["normalized_email"]
print("Total records with role-based emails:", len(role))
print("Unique role-based email addresses:", role.nunique())
print("Top role-based emails:")
print(role.value_counts().head(10))

print("\n=== SHARED EMAILS SUMMARY ===")
df_shared = pd.read_csv("shared_email_review.csv")
print("Total distinct shared email addresses:", len(df_shared))
print("Top 10 shared emails:")
for idx, r in df_shared.head(10).iterrows():
    print(f"  {r['email_address']}: {r['student_record_count']} records | Uni: {r['university']} | Colleges: {r['associated_colleges_count']}")

print("\n=== SAMPLE MOBILE MATCHES BY CLASSIFICATION ===")
mob = df[df["sample_mobile_number"].notna() & (df["sample_mobile_number"] != "")]
print("Matched mobile count:", len(mob))
print(mob["email_classification"].value_counts())
print("\nMobile match status breakdown:")
print(df["mobile_match_status"].value_counts())
