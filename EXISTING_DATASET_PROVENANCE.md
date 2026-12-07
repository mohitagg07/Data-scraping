# Findings from the four sample workbooks previously provided

The workbook-level audit was run separately against the files supplied in the conversation. This package keeps the personal data out of the ZIP; copy the workbooks to `inputs/` only if you want to re-run the aggregate-only audit locally.

## Observed record counts and sample/master relationship

- North file: 23,545 data records (23,546 physical worksheet rows including the header).
- Central file: 32,168 data records (32,169 physical worksheet rows including the header).
- North sample: 78 records; all 78 match the larger North file by normalized name, email, college and programme.
- Central sample: 104 records; all 104 match the larger Central file by normalized name, email, college and programme.
- The sample files have no header row: their first line is a data row.

## Commercial catalogue correlation

The count and field layout match public listings advertising:

- Students Database catalogue: `https://studentsdatabases.com/final-year-graduates/` advertises 23,546 North records and 32,169 Central records (physical row counts including one header row).
- Fiesto India North catalogue: `https://fiestoindia.com/student-database/products/bangalore-north-university-final-year-graduates-2025-26-batch-250914/` advertises 23,545 records.
- Fiesto India Central catalogue: `https://fiestoindia.com/student-database/products/bangalore-central-university-final-year-graduates-2025-26-batch-250913/` advertises 32,168 records.

This is a strong count/field match but **not proof** of the direct sender, original data-collection method, accuracy, consent or redistribution rights. Workbook `creator` and `lastModifiedBy` fields are editable metadata and are not proof of provenance.

## Interpretation

- “Bangalore North University” is not the same entity as Bangalore University (BU).
- “Bangalore Central University” appears to be a product/listing label related to Bengaluru City University naming; verify exact institution and current affiliation before merging.
- The advertised catalogue fields (name, college, mobile, email, programme) do not establish that mobile/email are current, owned by the named student, or authorized for commercial outreach.

The audit script outputs aggregate metrics, file hashes, duplicate patterns, and sample-to-master matching evidence without copying raw names, emails or numbers into its reports.
