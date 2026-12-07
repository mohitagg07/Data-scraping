import pandas as pd
from collections import Counter
import socket

df = pd.read_csv("clean_bachelors_master.csv")
unique_records = df[df["email_classification"] == "UNIQUE_PERSONAL"]
print(f"Total Unique Personal Records: {len(unique_records)}")

emails = unique_records["normalized_email"].dropna()

domains = [e.split("@")[1] for e in emails if "@" in e]
domain_counts = Counter(domains)

print(f"Total Unique Domains: {len(domain_counts)}")
print("\nTop 20 Domains in Unique Personal Emails:")
for dom, count in domain_counts.most_common(20):
    print(f"  @{dom}: {count} ({count/len(emails)*100:.2f}%)")

# Check major standard domains
major_domains = {"gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "icloud.com", "rediffmail.com", "yahoo.co.in"}
major_count = sum(cnt for dom, cnt in domain_counts.items() if dom in major_domains)
print(f"\nMajor Recognized Mail Providers: {major_count} ({major_count/len(emails)*100:.2f}%)")

# Other domains
other_domains = [(dom, cnt) for dom, cnt in domain_counts.items() if dom not in major_domains]
print(f"Other Domains Count: {len(other_domains)} domains, {sum(c for _, c in other_domains)} records")
print("\nTop 15 Other Domains:")
for dom, count in sorted(other_domains, key=lambda x: x[1], reverse=True)[:15]:
    print(f"  @{dom}: {count}")

# Check DNS/MX resolution for top other domains
print("\nTesting DNS MX/A record resolution for sample other domains:")
sample_other = [d for d, _ in sorted(other_domains, key=lambda x: x[1], reverse=True)[:15]]
for d in sample_other:
    try:
        ip = socket.gethostbyname(d)
        print(f"  @{d} -> Resolves to IP: {ip} (Domain exists)")
    except Exception as e:
        print(f"  @{d} -> Resolution Failed: {e}")
