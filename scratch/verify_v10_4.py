import csv

def check_file(path, expected_len=None):
    with open(path, encoding='utf-8-sig') as f:
        r = csv.DictReader(f)
        rows = list(r)
        print(f"{path}: rows={len(rows)}, fields={r.fieldnames[:8]}")
        if expected_len is not None:
            assert len(rows) == expected_len, f"Expected {expected_len}, got {len(rows)}"
        return rows

academic = check_file('output/v10_4/final_academic_records.csv', 546)
cands = check_file('output/v10_4/unique_student_candidates.csv', 540)
enriched = check_file('output/v10_4/student_contact_enriched.csv', 546)
audit = check_file('output/v10_4/identity_match_audit.csv', 1092)
rejected = check_file('output/v10_4/rejected_contact_matches.csv', 1092)
integrity = check_file('output/v10_4/contact_integrity_report.csv')

# Check first candidates
print("\nFirst 6 candidates in unique_student_candidates.csv:")
for c in cands[:6]:
    print(f"  {c['canonical_candidate_id']} : {c['full_name']} | {c['graduation_year_status']}")

# Check Dhanush P in academic records
dhanush_rows = [r for r in academic if r['full_name'] == 'Dhanush P']
print(f"\nDhanush P rows in final_academic_records: {len(dhanush_rows)}")
for r in dhanush_rows:
    print(f"  rec_id={r['student_record_id']}, cand_id={r['canonical_candidate_id']}, course={r['course']}")

# Check 8 component score columns in identity_match_audit
score_cols = [
    'name_score', 'university_score', 'college_score', 'course_score',
    'batch_score', 'provenance_score', 'identifier_score', 'consent_score', 'total_composite_score'
]
for col in score_cols:
    assert col in audit[0], f"Missing score column: {col}"
print(f"\nAll 8 score columns verified in identity_match_audit.csv: {score_cols}")

# Check zero contacts in enriched
emails = [r['email'] for r in enriched if r['email']]
phones = [r['mobile_number'] for r in enriched if r['mobile_number']]
print(f"\nEnriched contacts: emails={len(emails)}, phones={len(phones)}")
assert len(emails) == 0 and len(phones) == 0, "Non-zero contacts in enriched!"

print("\nALL V10.4 INTEGRITY CHECKS PASSED!")
