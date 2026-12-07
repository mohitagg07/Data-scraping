#!/usr/bin/env python3
"""Export a clearly labelled, source-backed sample from public academic records."""
import argparse
from pathlib import Path
import pandas as pd

STUDENT_COLUMNS = [
    "full_name", "university", "college_name", "programme", "academic_year",
    "student_status", "graduation_year", "mobile_number", "email_id",
    "academic_source_url", "academic_source_type", "academic_evidence",
    "contact_source_url", "contact_verification_status", "collected_at", "notes",
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--input', default='output/public_academic_records.csv')
    ap.add_argument('--n', type=int, default=50)
    ap.add_argument('--out', default='output/student_sample_50.csv')
    args = ap.parse_args()
    if args.n < 1:
        ap.error('--n must be at least 1')
    in_path = Path(args.input)
    if not in_path.exists():
        raise SystemExit(f'Input file {in_path} does not exist. Run the scraper pipeline first.')
    df = pd.read_csv(in_path, dtype=str).fillna('')
    if df.empty:
        raise SystemExit('No extracted rows available. Run the official-source pipeline first.')

    # Ensure required columns exist
    for col in STUDENT_COLUMNS:
        if col not in df.columns:
            df[col] = ''

    df = df[df['full_name'].str.strip().ne('')].copy()
    df = df.drop_duplicates(subset=['university', 'full_name', 'programme', 'graduation_year'])

    # Sort priority: records with contacts first, then verified graduation year, then programme
    df['_has_contact'] = df['mobile_number'].str.strip().ne('') | df['email_id'].str.strip().ne('')
    df['_has_year'] = df['graduation_year'].str.strip().ne('')
    df = df.sort_values(['_has_contact', '_has_year', 'full_name'], ascending=[False, False, True]).head(args.n)
    df.drop(columns=['_has_contact', '_has_year'], inplace=True, errors='ignore')

    df = df[STUDENT_COLUMNS]
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False, encoding='utf-8-sig')
    print(f'Wrote {len(df)} records to {out_path}; requested {args.n}.')
    if len(df) < args.n:
        print('Fewer records were available than requested; the script does not fabricate or pad records.')


if __name__ == '__main__':
    main()
