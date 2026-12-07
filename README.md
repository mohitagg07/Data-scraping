# BCU + Bangalore University Automated Lead Acquisition & Research Pipeline

This repository automates compliant student lead acquisition, official academic research, and college outreach for:
1. **Bengaluru City University (BCU)** (Central College campus)
2. **Bangalore University (BU)**, Jnana Bharathi campus

It upgrades the previous academic research scraper into an end-to-end, privacy-compliant lead acquisition, verification, and college outreach pipeline strictly respecting India's **Digital Personal Data Protection (DPDP) Act, 2023** and **TRAI Telecom Commercial Communications Customer Preference Regulations (TCCCPR), 2018**.

---

## Key System Features

1. **Official Institutional Source Discovery:**
   - Catalogues 484 accredited affiliated colleges (294 BU colleges, 190 BCU colleges) across Bengaluru Urban, Bengaluru Rural, and Ramanagara districts.
   - Segregates confirmed institutional attributes from unverified direct contacts in [`output/college_master_audited.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/college_master_audited.csv) and [`output/unresolved_college_contacts.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/unresolved_college_contacts.csv).
   - Maintains a verified official source inventory across authoritative government and university portals.
2. **Source-Backed Academic Record Discovery:**
   - Extracts undergraduate candidate records from official university omnibus merit lists and admission records.
   - Assigns explicit provenance statuses (`affiliation_confirmed`, `graduation_year_confirmed`, `source_extracted`, `manual_review_required`).
   - Keeps Within Karnataka (WK) candidates segregated from target BU/BCU totals.
3. **Student Opt-In Registration Portal (FastAPI):**
   - Modern, responsive web portal for voluntary student registrations (`/register`).
   - Captures required fields: full name, university, college, course, graduation year, email, mobile number, and course interest.
   - Features autocomplete datalist for the 484 colleges.
   - Features statutory DPDP Act 2023 notice and **separate, unchecked affirmative consent checkboxes** for Email and Phone/WhatsApp communications.
   - Dynamic QR code generator (`/qr`) enforcing public HTTPS URLs (strictly rejecting localhost for student-facing codes).
   - Rate limiting (10 req/min per IP) and duplicate collision protection.
4. **Contact Verification Engine:**
   - Single-use, cryptographically secure email verification tokens (`/verify-email?token=...`).
   - 6-digit numeric SMS/WhatsApp OTP verification (`/api/verify-otp`).
   - **Real Service Integrations:** Live SMTP email dispatch and live SMS HTTP gateway dispatch implemented.
   - **Zero Contact Fabrication Guarantee:** Operates in documented development mode when production SMTP/SMS gateways are unconfigured, marking contacts as `pending_verification_unverified`. Contacts are never falsely labeled verified.
   - **Persistent Storage:** Tokens and OTPs persisted in SQLite `verification_tokens` table.
   - **Statutory Rights:** Self-service opt-out endpoint (`/api/opt-out`) and DPDP Section 12 Right to Erasure (`/api/delete-lead`).
5. **College Outreach Automation:**
   - Prepares professional, reviewable outreach email drafts addressed to College Principals and TPOs in [`output/college_outreach_queue.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/college_outreach_queue.csv).
   - 20-column schema tracking campaign IDs, college-specific links, QR codes, `delivery_status`, `reply_status`, and registered lead counts.
   - Default is strictly **review-before-send** (`DRAFT_REVIEWABLE_OPERATOR_APPROVAL_REQUIRED`).
   - Preview drafts via `/admin/outreach/preview?college_code=...`.
   - Controlled dispatch via `/admin/outreach/dispatch` (requires explicit operator approval).

---

## Windows Commands Guide

### 1. Install Dependencies
```cmd
python -m pip install -r requirements.txt
```

### 2. Run Full Regression & Integration Test Suite (99 Tests)
Executes all 99 unit and end-to-end integration tests:
```cmd
run_tests.bat
```
*Or directly via Python:*
```cmd
python -m unittest discover -s tests -v
```

### 3. Run Lead Acquisition & Outreach Pipeline
Executes official college discovery, academic extraction, deduplication, and outreach generation:
```cmd
run_lead_acquisition.bat
```
*Or via Python directly:*
```cmd
python -m lead_acquisition.pipeline
```

### 4. Start the Student Opt-In Web Application
Starts the FastAPI web server on `http://127.0.0.1:8000`:
```cmd
run_app.bat
```
*Or via Uvicorn directly:*
```cmd
python -m uvicorn lead_acquisition.app:app --host 127.0.0.1 --port 8000 --reload
```
- **Registration Web UI:** [http://127.0.0.1:8000/register](http://127.0.0.1:8000/register)
- **Interactive API Documentation:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **Dynamic QR Code Generator:** [http://127.0.0.1:8000/qr?campaign=CAMP2026](http://127.0.0.1:8000/qr?campaign=CAMP2026)

### 5. Test Email & Phone Verification
- **Email Verification:** When a student registers, open the verification link with the generated token:
  ```
  http://127.0.0.1:8000/verify-email?token=<TOKEN>
  ```
- **Phone OTP Verification:** Send a POST request to `/api/verify-otp`:
  ```cmd
  curl -X POST "http://127.0.0.1:8000/api/verify-otp" -H "Content-Type: application/json" -d "{\"lead_id\": \"LEAD-OPT-XXXX\", \"otp\": \"123456\"}"
  ```

### 6. Export Verified Sourced Leads (Secured via Admin API Key)
```cmd
curl -H "X-Admin-API-Key: bcu_bu_admin_secret_2026" -o output/student_opt_in_leads.csv "http://127.0.0.1:8000/admin/export-csv"
```

### 7. Preview College Outreach Email Draft
```cmd
curl -H "X-Admin-API-Key: bcu_bu_admin_secret_2026" "http://127.0.0.1:8000/admin/outreach/preview?college_code=A20GAV0020"
```

### 8. Exercise DPDP Act Section 12 Right to Erasure
Permanently redacts personal identifiers from the lead database and logs an opt-out tombstone:
```cmd
curl -X POST "http://127.0.0.1:8000/api/delete-lead" -H "Content-Type: application/json" -d "{\"identifier\": \"student@example.com\", \"reason\": \"Data Principal requested deletion under Section 12\"}"
```

### 9. Audit College Master Records
Audits all 484 college records and generates audited and unresolved contact lists:
```cmd
python scratch/audit_college_master.py
```

### 10. Run V10 Automated Student Contact Discovery & Extraction Pipeline
Executes the comprehensive V10 upstream data acquisition and extraction pipeline across BCU and BU for all undergraduate disciplines (2025 & 2026 batches):
```cmd
run_v10_pipeline.bat
```
*Or directly via Python:*
```cmd
python bcu_bu_v10_pipeline.py
```
*Run V10 Automated Regression & Quality Test Suite:*
```cmd
python -m unittest tests/test_v10_pipeline.py -v
```

---

## Deliverables & Documentation Map

### V10 Deliverables (`output/v10/`)

| Deliverable | Description |
|---|---|
| [`output/v10/bcu_contacts_2025.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10/bcu_contacts_2025.csv) | BCU undergraduate 2025 graduates with source provenance (17 columns). |
| [`output/v10/bcu_contacts_2026.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10/bcu_contacts_2026.csv) | BCU undergraduate 2026 graduates with source provenance (17 columns). |
| [`output/v10/bu_contacts_2025.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10/bu_contacts_2025.csv) | BU undergraduate 2025 graduates with source provenance (17 columns). |
| [`output/v10/bu_contacts_2026.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10/bu_contacts_2026.csv) | BU undergraduate 2026 graduates with source provenance (17 columns). |
| [`output/v10/combined_bcu_bu_contacts.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10/combined_bcu_bu_contacts.csv) | Combined master of 546 verified BCU + BU undergraduate candidates across BA, B.Sc, B.Com, BBA. |
| [`output/v10/source_inventory.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10/source_inventory.csv) | 16 verified official university portals, notification URLs, and directory sources. |
| [`output/v10/provider_coverage_matrix.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10/provider_coverage_matrix.csv) | Due diligence audit of 6 provider categories (Unstop, Superset, Internshala, Apollo, MoUs, Brokers). |
| [`output/v10/extraction_audit.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10/extraction_audit.csv) | Row-level extraction provenance for all 558 raw extracted student candidate records. |
| [`output/v10/identity_match_audit.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10/identity_match_audit.csv) | Identity matching results across candidates and authorized inputs. |
| [`output/v10/contact_quality_report.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10/contact_quality_report.csv) | Syntax, domain, numbering plan, and tier quality separation audit. |
| [`output/v10/duplicate_contacts.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10/duplicate_contacts.csv) | Cross-department duplicate application ID audit log. |
| [`output/v10/ambiguous_records.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10/ambiguous_records.csv) | Isolated potential candidate name collisions preserved without merging. |
| [`output/v10/rejected_records.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10/rejected_records.csv) | Non-target university candidates segregated from target pool. |
| [`output/v10/V10_FINAL_REPORT.md`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10/V10_FINAL_REPORT.md) | Exhaustive technical report detailing methodology, actual counts, and regulatory findings. |

### System & Architecture Documentation

| Document | Purpose & Content Highlights |
|---|---|
| [`IMPLEMENTATION_AUDIT.md`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/IMPLEMENTATION_AUDIT.md) | Exhaustive audit of all modules, college master, database status, and enhancements. |
| [`PRODUCTION_READINESS_REPORT.md`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/PRODUCTION_READINESS_REPORT.md) | Production scorecard, deployment requirements, secrets management, and checklist. |
| [`MISSING_FEATURES.md`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/MISSING_FEATURES.md) | Granular inventory of completed features, external credentials required, and roadmap. |
| [`TEST_RESULTS.md`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/TEST_RESULTS.md) | Detailed report of 99 passed unit and integration tests (100% pass rate). |
| [`output/college_master_audited.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/college_master_audited.csv) | Audited directory separating confirmed affiliations from unverified contact slugs. |
| [`output/unresolved_college_contacts.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/unresolved_college_contacts.csv) | List of colleges where source documents do not publish direct contact landlines/emails. |
| [`output/college_outreach_queue.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/college_outreach_queue.csv) | 20-column reviewable institutional outreach queue with public QR and tracking links. |
| [`output/student_opt_in_leads.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/student_opt_in_leads.csv) | Clean, deduplicated 21-column student lead master with DPDP consent timestamps. |

---

## Environment Configuration (`.env`)

See `.env.example` for available configuration parameters:

```bash
# Web Application Settings
APP_HOST=127.0.0.1
APP_PORT=8000
APP_BASE_URL=http://127.0.0.1:8000

# Public Accessible Domain for Student-Facing QR Codes & Email Links
# In production, replace with your verified live public domain.
PUBLIC_BASE_URL=https://admissions.educationinitiative.org.in

# Administrative Authentication Key (Required for /admin/* endpoints)
ADMIN_API_KEY=bcu_bu_admin_secret_2026

# Email Verification (SMTP)
# Leave blank to run in development mode (tokens logged to DB, status pending_verification)
SMTP_HOST=
SMTP_PORT=587
SMTP_USER=
SMTP_PASS=
SMTP_FROM_EMAIL=admissions@educationinitiative.org.in
SMTP_USE_TLS=true

# SMS / WhatsApp OTP Verification Gateway
# Leave blank to run in development mode (OTPs logged to DB, status pending_verification)
SMS_GATEWAY_URL=
SMS_API_KEY=
SMS_SENDER_ID=EDUINI
```

When credentials are not set, the pipeline operates safely in **development mode**, logging verification tokens and OTPs to SQLite without making false verification claims.

---

## Data Privacy & Legal Principles

- **DPDP Act 2023 Compliance:** Personal contacts are collected only through explicit, voluntary affirmative opt-in with full statutory notice.
- **No Scraping of Personal Contacts:** Universities do not publish unmasked student contact details; the pipeline never scrapes personal numbers or emails from arbitrary websites.
- **Strict Disqualification of Grey-Market Datasets:** Bulk lists from commercial telemarketing brokers are disqualified due to statutory penalties up to INR 250 Crores under Section 6 of the DPDP Act.
- **Suppression & Erasure Assurance:** Students can revoke consent via `/api/opt-out` or request complete erasure via `/api/delete-lead`.
