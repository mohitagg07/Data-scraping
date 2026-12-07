import sys
from pathlib import Path
sys.path.insert(0, ".")
from v10_5_engine.college_partnerships import generate_tpo_partnership_kit

kit = generate_tpo_partnership_kit()
print(f"Total kit items: {len(kit)}")
for i, item in enumerate(kit):
    cname = item["college_name"]
    email = item.get("contact_email") or item.get("official_email")
    phone = item.get("contact_phone") or item.get("official_phone")
    url = item.get("source_url")
    desig = item.get("tpo_designation")
    print(f"{i+1:2d} | {cname} | {desig} | {email} | {phone} | {url}")
