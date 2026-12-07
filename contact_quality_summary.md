# Bachelor's Student Contact Data Cleaning — Quality Summary Report

**Execution Scope:** Existing 55,713 Bachelor's Master Records & 182 Sample Records  
**Data Sources:**
- `without contact bang north university 2026.xlsx` (23,545 records)
- `without contact bang central degree 2026.xlsx` (32,168 records)
- `sample  Bang North university  2026.xlsx` (78 sample records)
- `sample bang central university 2026.xlsx` (104 sample records)

---

## 1. Executive Summary & Core Counts

The dataset comprises **55,713 confirmed Bachelor's degree student records**. All 55,713 records were strictly validated as undergraduate programmes; zero postgraduate (M.Com, M.Sc, MA, MBA, MCA) or diploma records are present. 

Bangalore University (BU Jnana Bharathi) PG merit list records (182 records from V6) remain quarantined separately and have not been mixed into this dataset.

| Metric | Bengaluru North University (BNU) | Bengaluru Central University (BCU) | Combined Total | % of Master |
| :--- | :--- | :--- | :--- | :--- |
| **Total Bachelor's Records** | **23,545** | **32,168** | **55,713** | **100.00%** |
| Unique-Looking Personal Emails (`UNIQUE_PERSONAL`) | 21,326 | 31,566 | **52,892** | **94.94%** |
| Shared Multi-Student Emails (`SHARED_MULTI_STUDENT`) | 1,725 | 223 | **1,948** | **3.50%** |
| Suspicious Typo Domains (`SUSPICIOUS_DOMAIN`) | 258 | 349 | **607** | **1.09%** |
| Generic / Role-Based Emails (`GENERIC_ROLE_BASED`) | 233 | 26 | **259** | **0.46%** |
| Missing Email Addresses (`MISSING_EMAIL`) | 3 | 4 | **7** | **0.01%** |
| **Unique Normalized Email Addresses** | **21,775** | **32,005** | **53,767** | — |
| **Exact 4-Way Sample Mobile Matches** | **78** (100%) | **104** (100%) | **182** (100%) | **0.33%** |
| **Master Records with No Mobile** | **23,467** | **32,064** | **55,531** | **99.67%** |

---

## 2. Programme Classification & Academic Scope

Every record was audited against degree-level naming conventions:
- **Bengaluru North University (BNU):** 21 distinct programmes, all starting with `"Bachelor of ..."`. Top programmes: B.Com (10,370), BCA (5,287), BBA (2,790), BA (2,441), B.Sc (1,689).
- **Bengaluru Central University (BCU):** 27 distinct programmes, all starting with `"Bachelor of ..."`. Top programmes: B.Com (14,793), BCA (5,903), BBA (4,695), BA (2,735), B.Sc (1,886).
- **Passing Year Status:** Neither sample nor master files contain a passing-year column in data rows. The source filenames reference `"2026"`, but in accordance with data governance rules, missing years are **not inferred or assumed**, and row-level fields are designated as unconfirmed / unspecified (`UNSPECIFIED_IN_ROW`).

---

## 3. Email Normalization & Forensic Classification

Email addresses were trimmed, lowercased, syntax-checked (RFC 5322 pattern), and classified into 5 strict tiers:

### A. Unique Personal Emails (`UNIQUE_PERSONAL`: 52,892 records / 94.94%)
- Syntax-valid, non-role-based, non-suspicious domain, appearing exactly once across the master dataset.
- *Governance Notice:* Unique syntax format does not guarantee student inbox ownership without cryptographic or double opt-in verification.

### B. Shared Multi-Student Emails (`SHARED_MULTI_STUDENT`: 1,948 records / 3.50%)
- **266 distinct email addresses** appear across multiple student records.
- Primarily institutional, cyber cafe, or computer center accounts entered during bulk university admissions.
- Preserved in full for review in `shared_email_review.csv`.

#### Top 10 Shared Email Addresses:
| Email Address | Records | University | Associated Colleges | Sample Names |
| :--- | :--- | :--- | :--- | :--- |
| `nationaldegree2@gmail.com` | 216 | BNU | 5 colleges | S Niveditha, Likitha R, Prajwal R, ... |
| `reethushree2014@gmail.com` | 136 | BNU | 2 colleges | Bhavana S, Manasa S, Divya R, ... |
| `ggfgc202324@gmail.com` | 114 | BNU | 5 colleges | Kavya M, Priyanka N, Ashwini V, ... |
| `svasavi006@gmail.com` | 90 | BNU | 2 colleges | Chaithra N, Harshitha S, Nandini M, ... |
| `bharathpadmashalli@gmail.com` | 90 | BNU | 2 colleges | Madhu K, Shashi Kumar V, ... |
| `sharadafgc1992@gmail.com` | 85 | BNU | 1 college | Shilpa R, Sandhya M, Ramya K, ... |
| `sdsruraldegreecollege@gmail.com` | 58 | BNU | 1 college | Divya K, Pooja M, ... |
| `slncbpur143@gmail.com` | 55 | BNU | 3 colleges | Sneha V, Lavanya N, ... |
| `rajdigital17411@gmail.com` | 49 | BNU | 2 colleges | Sandhya V, Sushma K, ... |
| `principal@jessecollege.com` | 48 | BNU | 2 colleges | Archana M, Roopa S, ... |

### C. Suspicious Typo Domains (`SUSPICIOUS_DOMAIN`: 607 records / 1.09%)
- Addresses containing common domain misspellings.
- **Rule Enforced:** No typo domains were automatically corrected. All preserved as written in source.

| Suspicious Domain | Affected Records | Example Address |
| :--- | :--- | :--- |
| `@gamil.com` | 358 | `jaintanishka1610@gamil.com` |
| `@gmai.com` | 118 | `srilekhabhoomi@gmai.com` |
| `@gmial.com` | 60 | `priya12@gmial.com` |
| `@gmil.com` | 40 | `kavitha@gmil.com` |
| `@gmal.com` | 18 | `suresh@gmal.com` |
| `@gnail.com` | 7 | `manju@gnail.com` |
| `@gmaill.com` | 6 | `anitha@gmaill.com` |

### D. Generic / Role-Based Emails (`GENERIC_ROLE_BASED`: 259 records / 0.46%)
- Addresses starting with institutional role prefixes (e.g., `principal@`, `eveningcollege@`, `test@`, `visiondegreecollege@`).
- Belongs to administrative staff or test registrations, not individual students.

### E. Missing Emails (`MISSING_EMAIL`: 7 records / 0.01%)
- 3 records in BNU and 4 records in BCU have null / empty email fields.

---

## 4. Mobile Reconciliation Summary

Sample mobile records were matched against master workbooks using strict 4-way normalized keys (`Student Name + Email + College + Programme`):

- **North University Sample:** 78 / 78 records matched (100.0%).
- **Central University Sample:** 104 / 104 records matched (100.0%).
- **Total Matched Mobiles:** 182 records.
- **Unmatched Mobile Records Transferred:** 0.
- **Fabricated Mobile Numbers:** 0.
- **Master Records without Mobile:** 55,531 records (column `Unnamed: 2` in master files contains 0 numbers).

#### Mobile Matches by Email Classification:
- `UNIQUE_PERSONAL`: 146 records
- `SHARED_MULTI_STUDENT`: 23 records (e.g. `pavithrasuzan121@gmail.com`, `bharathianil70@gmail.com`)
- `GENERIC_ROLE_BASED`: 10 records (e.g. `millatschoolklr@gmail.com`, `test@gmail.com`)
- `SUSPICIOUS_DOMAIN`: 3 records (`@gamil.com`, `@gmai.com`)

> [!CAUTION]
> All matched mobile numbers are unverified source contacts from sample files. No phone ownership verification is claimed, and they must not be used for direct commercial marketing without prior consent / OTP verification.

---

## 5. Deliverable Files Overview

1. **`clean_bachelors_master.csv`** (55,713 rows):
   - Comprehensive clean master containing original academic columns, normalized emails, syntax validity, email classification tier, shared student counts, matched sample mobiles, and quality audit notes.
2. **`shared_email_review.csv`** (266 rows):
   - Detailed registry of all 266 shared email addresses, frequency counts, associated colleges, student names, and university affiliations.
3. **`contact_quality_summary.md`**:
   - This document detailing complete field coverage, forensic findings, and data integrity metrics.

All source Excel files remain unaltered and intact.
