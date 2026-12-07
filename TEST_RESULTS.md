# BCU + Bangalore University: Test Execution Results

**Execution Date:** 2026-10-31  
**Runner:** Python `unittest`  
**Command:** `python -m unittest discover -s tests -v`  
**Execution Runtime:** ~5.34 seconds  
**Total Tests Executed:** **99**  
**Pass Rate:** **100.0% (99 Passed, 0 Failures, 0 Errors, 0 Skipped)**  

---

## 1. Summary by Test Suite

| Test Module | Test File | Tests Run | Result | Focus Area |
|---|---|---|---|---|
| **End-to-End Production Readiness** | [`tests/test_e2e_lead_acquisition.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/tests/test_e2e_lead_acquisition.py) | **10** | **ALL PASS** | 10 lifecycle operations: registration, consent, tokens, OTPs, opt-out, duplicates, campaigns, export auth, quarantine, public QR. |
| **Lead Acquisition Pipeline** | [`tests/test_lead_acquisition_pipeline.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/tests/test_lead_acquisition_pipeline.py) | **13** | **ALL PASS** | URL provenance, BCU vs BU separation, deduplication, state transitions, zero-synthetic verification. |
| **Academic Discovery (V6)** | [`tests/test_undergraduate_v6.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/tests/test_undergraduate_v6.py) | **9** | **ALL PASS** | 182 target records, 97 WK records, homonym collision handling, rank reconciliation, QA report. |
| **Academic Discovery (V5)** | [`tests/test_undergraduate_v5.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/tests/test_undergraduate_v5.py) | **16** | **ALL PASS** | OCR numeric doubling fixes (preserving true ranks 11 and 22), WK separation, quality metrics. |
| **Academic Discovery (V4)** | [`tests/test_undergraduate_v4.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/tests/test_undergraduate_v4.py) | **7** | **ALL PASS** | Live official URL reconciliation, academic evidence repair. |
| **Academic Discovery (V3)** | [`tests/test_undergraduate_v3.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/tests/test_undergraduate_v3.py) | **6** | **ALL PASS** | Name cleanup, initials preservation, recent-graduate filter (2024–2026). |
| **Academic Discovery (V2)** | [`tests/test_undergraduate_v2.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/tests/test_undergraduate_v2.py) | **4** | **ALL PASS** | Name validation, rejected records schema, zero synthetic contacts. |
| **Core Parser & Seed Engine** | [`tests/test_core.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/tests/test_core.py) | **11** | **ALL PASS** | URL normalization, domain allowlist, reversed PDF text decoding, HTML institution tables. |
| **Contact Enrichment (V8)** | [`tests/test_contact_enrichment_v8.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/tests/test_contact_enrichment_v8.py) | **12** | **ALL PASS** | Provider feasibility matrix, zero-synthetic contact assertions, college resolution. |
| **Contact Enrichment (V7)** | [`tests/test_contact_enrichment_v7.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/tests/test_contact_enrichment_v7.py) | **8** | **ALL PASS** | Priority column ordering, composite matching, ambiguous candidate monitoring. |
| **Authorized Enrichment (V5)** | [`tests/test_authorized_enrichment_v5.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/tests/test_authorized_enrichment_v5.py) | **3** | **ALL PASS** | Restriction phrase overrides, unapproved source rejection, ownership claims. |

---

## 2. Granular End-to-End Test Verification (Section 6 Requirements)

All 10 required end-to-end integration tests in [`tests/test_e2e_lead_acquisition.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/tests/test_e2e_lead_acquisition.py) executed in isolated development mode using a temporary SQLite database, with zero synthetic data pollution into the production database:

| # | Test Method | Tested Lifecycle Action | Outcome | Verification Method |
|---|---|---|---|---|
| **1** | `test_01_student_registration` | Student Registration | **PASS** | Validates HTTP 200, valid `lead_id` issuance (`LEAD-OPT-XXXX`), pending status assignments, and non-empty token/OTP generation. |
| **2** | `test_02_consent_storage` | Consent Storage | **PASS** | Verifies separate storage of `email_consent = 'granted'` and `phone_consent = 'not_granted'`, statutory version `DPDP_CONSENT_V2_2026_10`, and ISO UTC timestamps. |
| **3** | `test_03_email_verification_lifecycle` | Email Verification Lifecycle | **PASS** | Redeems token via `/verify-email?token=...`, confirms HTTP 200 success HTML, and validates state transition to `verified_token_confirmed` in SQLite. |
| **4** | `test_04_otp_verification_lifecycle` | OTP Verification Lifecycle | **PASS** | Tests invalid OTP rejection (HTTP 400), valid OTP redemption via `/api/verify-otp`, and state transition to `verified_otp_confirmed` in SQLite. |
| **5** | `test_05_opt_out_and_erasure` | Opt-Out & DPDP Section 12 Erasure | **PASS** | Tests `/api/opt-out` status transition to `opted_out`; tests `/api/delete-lead` permanent redaction (`[DELETED_PER_DPDP_SECTION_12]`, `erased@dpdp.erased`) and suppression tombstone logging. |
| **6** | `test_06_duplicate_handling` | Duplicate & Abuse Protection | **PASS** | Re-registers identical email with updated name; confirms record collapses into single existing `lead_id`, preventing duplicate identity entries. |
| **7** | `test_07_college_campaign_tracking` | College Campaign Tracking | **PASS** | Verifies college affiliation (`B.N.M Degree College`) and unique campaign ID (`CAMP_COLLEGE_A20GAV0020`) are stored and tracked. |
| **8** | `test_08_lead_export_and_admin_auth` | Lead Export & Admin Auth | **PASS** | Tests HTTP 401 Unauthorized when accessing `/admin/export-csv` without key; tests HTTP 200 with valid 21-column CSV export when passing `ADMIN_API_KEY`. |
| **9** | `test_09_unauthorized_import_rejection` | Unauthorized Import Rejection | **PASS** | Ingests unverified broker row lacking consent; verifies immediate quarantine into `import_audit.csv` with reason `UNVERIFIED_OR_VAGUE_CONTACT_SOURCE`. |
| **10** | `test_10_public_url_configuration_and_qr` | Public Base URL & Non-Localhost QR | **PASS** | Verifies that student-facing QR code SVGs strictly encode `PUBLIC_BASE_URL` and contain zero occurrences of `127.0.0.1` or `localhost`. |

---

## 3. Test Execution Command

To re-run the entire test suite on Windows at any time:
```cmd
run_tests.bat
```
Or directly via Python:
```cmd
python -m unittest discover -s tests -v
```
