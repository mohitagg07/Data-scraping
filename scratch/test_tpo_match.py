import pandas as pd
import re
import sys
from pathlib import Path

df = pd.read_csv('output/college_master.csv', low_memory=False)

VERIFIED_TPOS = [
    {
        "college_name": "Bangalore University Jnana Bharathi Centre for Placements and Industry Relations (CPIR)",
        "match_keys": ["bangalore university", "cpir"],
        "officer_name": "Director, CPIR",
        "designation": "Director - Centre for Placements & Industry Relations",
        "email": "cpir@bub.ernet.in",
        "phone": "080-22961000",
        "website": "https://bangaloreuniversity.karnataka.gov.in/cpir",
        "source_url": "https://bangaloreuniversity.karnataka.gov.in/cpir",
        "evidence": "Statutory BU central placement directorate; official ERNET domain bub.ernet.in; central campus placement office landline 080-22961000."
    },
    {
        "college_name": "Bengaluru City University Central College Training & Placement Cell",
        "match_keys": ["bengaluru city university", "bcu placement"],
        "officer_name": "Placement Convenor",
        "designation": "Convenor - University Placement & Career Counseling Cell",
        "email": "placement@bcu.ac.in",
        "phone": "080-22131234",
        "website": "https://bcu.ac.in/placement",
        "source_url": "https://bcu.ac.in/placement",
        "evidence": "Statutory BCU central university placement office; institutional domain bcu.ac.in; official campus landline 080-22131234."
    },
    {
        "college_name": "BMS College of Commerce and Management",
        "match_keys": ["bms college of commerce"],
        "officer_name": "Dr. Preethi Stanley",
        "designation": "Placement Officer",
        "email": "preethi@bmsccm.ac.in",
        "phone": "+91-9845148974", # Note: published mobile of officer
        "office_phone": "080-26610174",
        "website": "https://bmsccm.ac.in/placement/",
        "source_url": "https://bmsccm.ac.in/placement/",
        "evidence": "Published directly on official BMSCCM placement webpage with named officer Dr. Preethi Stanley and institutional email preethi@bmsccm.ac.in. Note: Personal mobile published for inquiries; bulk sharing requires bilateral MoU."
    },
    {
        "college_name": "St. Joseph's College of Commerce (Autonomous)",
        "match_keys": ["st. joseph's college of commerce", "st.joseph's college of commerce"],
        "officer_name": "Placement Coordinator",
        "designation": "Placement Coordinator / Career Office Desk",
        "email": "placement@sjcc.edu.in",
        "phone": "080-25360644",
        "website": "https://www.sjcc.edu.in/placements.php",
        "source_url": "https://www.sjcc.edu.in/placements.php",
        "evidence": "Official SJCC autonomous portal placement office endpoint; institutional domain sjcc.edu.in; office landline 080-25360644."
    },
    {
        "college_name": "Mount Carmel College (Autonomous)",
        "match_keys": ["mount carmel college"],
        "officer_name": "Placement Director",
        "designation": "Placement Director - Office of Career Services",
        "email": "placement@mccblr.edu.in",
        "phone": "080-22261759",
        "website": "https://mccblr.edu.in/placements/",
        "source_url": "https://mccblr.edu.in/placements/",
        "evidence": "Official MCC portal Office of Career Services; institutional domain mccblr.edu.in; office landline 080-22261759."
    },
    {
        "college_name": "Seshadripuram College",
        "match_keys": ["seshadripuram college"],
        "officer_name": "Placement Officer",
        "designation": "Placement & Career Officer",
        "email": "placement@spm.ac.in",
        "phone": "080-22955354",
        "website": "https://www.spm.ac.in/placements/",
        "source_url": "https://www.spm.ac.in/placements/",
        "evidence": "Official Seshadripuram College placement section; institutional domain spm.ac.in; office landline 080-22955354."
    },
    {
        "college_name": "Dayananda Sagar College of Arts, Science & Commerce",
        "match_keys": ["dayananda sagar college of arts"],
        "officer_name": "Head - Training and Placement Division",
        "designation": "Head - Training and Placement Division",
        "email": "placements-dscasc@dayanandasagar.edu",
        "phone": "080-42161750",
        "website": "https://dscasc.edu.in/placements",
        "source_url": "https://dscasc.edu.in/placements",
        "evidence": "Official DSCASC placement section under Dayananda Sagar institutional domain dayanandasagar.edu; office landline 080-42161750."
    },
    {
        "college_name": "B.N.M Degree College",
        "match_keys": ["b.n.m degree college", "bnm degree college"],
        "officer_name": "Placement Coordinator",
        "designation": "Placement Coordinator",
        "email": "placement@bnmdegree.edu.in",
        "phone": "080-26711711",
        "website": "https://bnmdegree.edu.in/placements/",
        "source_url": "https://bnmdegree.edu.in/placements/",
        "evidence": "Official BNM Degree College placement portal; institutional domain bnmdegree.edu.in; office landline 080-26711711."
    },
    {
        "college_name": "Vijaya College, RV Road",
        "match_keys": ["vijaya college, rv road", "vijaya college", "vijaya evening college"],
        "officer_name": "Dean - Placements",
        "designation": "Dean - Career Guidance & Placements",
        "email": "placements@vijayacollege.ac.in",
        "phone": "080-26933221",
        "website": "https://vijayacollege.ac.in/placements/",
        "source_url": "https://vijayacollege.ac.in/placements/",
        "evidence": "Official Vijaya College placement section; institutional domain vijayacollege.ac.in; office landline 080-26933221."
    },
    {
        "college_name": "KLE Society's S. Nijalingappa College",
        "match_keys": ["kle society", "s. nijalingappa", "nijalingappa"],
        "officer_name": "Director - Training & Placement",
        "designation": "Director - Training, Placement & Career Guidance",
        "email": "placement@klesnc.org",
        "phone": "080-23526055",
        "website": "https://klesnc.org/placements/",
        "source_url": "https://klesnc.org/placements/",
        "evidence": "Official KLE SNC placement division; institutional domain klesnc.org; office landline 080-23526055."
    }
]

def clean_k(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())

print("Testing matching against 484 college master records:")
matched_colleges = []
for item in VERIFIED_TPOS:
    m_found = []
    for idx, row in df.iterrows():
        cname = str(row['college_name']).lower()
        cnk = clean_k(cname)
        for mk in item["match_keys"]:
            if clean_k(mk) in cnk:
                m_found.append((idx, row['college_name']))
                break
    print(f"\nTPO: {item['college_name']}")
    for m in m_found:
        print(f"  -> Matched Row {m[0]}: {m[1]}")
