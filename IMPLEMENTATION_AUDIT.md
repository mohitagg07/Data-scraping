# BCU + Bangalore University: Implementation Audit Report

**Audit Date:** 2026-10-31  
**Regulatory Framework:** Digital Personal Data Protection (DPDP) Act, 2023 | TRAI TCCCPR 2018  
**Scope:** Automated Lead Acquisition, Academic Discovery, College Master, Verification Engine & Outreach Architecture  
**Execution Environment:** Windows Shell / Python 3  

---

## 1. Executive Audit Summary

This implementation audit evaluates the codebase against the project requirements and production specifications. The system automates student lead acquisition and institutional outreach for **Bengaluru City University (BCU)** and **Bangalore University (BU)**.

### High-Level Component Status

| Component | Module | Implementation Status | Key Findings & Enhancements |
|---|---|---|---|
| **Student Opt-In Portal** | [`lead_acquisition/app.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/lead_acquisition/app.py) | **Implemented & Hardened** | Full UI with DPDP statutory notice, separate unchecked consent checkboxes, autocomplete for 484 colleges, rate limiting, duplicate protection, Section 12 erasure, Admin API key authentication. |
| **Contact Verification Engine** | [`lead_acquisition/contact_verification.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/lead_acquisition/contact_verification.py) | **Implemented & Integrated** | Cryptographic token and 6-digit numeric OTP generation. Real SMTP email transmission and real SMS gateway HTTP dispatch implemented. Persistent SQLite token storage; zero contact fabrication guarantee. |
| **Institutional College Master** | [`lead_acquisition/college_discovery.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/lead_acquisition/college_discovery.py) | **Audited & Reconciled** | 484 accredited affiliated colleges (294 BU, 190 BCU). Corrected syntactic `principal.nan@` email bug. Segregated confirmed institutional attributes from unverified direct contact endpoints into [`college_master_audited.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/college_master_audited.csv) and [`unresolved_college_contacts.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/unresolved_college_contacts.csv). |
| **College Outreach Queue** | [`lead_acquisition/college_outreach.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/lead_acquisition/college_outreach.py) | **Implemented & Automated** | 484 institutional email drafts with unique tracking IDs, college-specific registration links, public QR codes, delivery status, reply/follow-up tracking, draft preview, and lead count aggregation. Strict review-before-send gate. |
| **Authorized Import Gate** | [`lead_acquisition/authorized_import.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/lead_acquisition/authorized_import.py) | **Implemented** | Strict provenance checking (`permission_basis`, `permission_reference`, `allowed_use`, `consent_status`). Automatically quarantines unverified broker data. |
| **Academic Discovery** | [`bcu_bu_ug_v6_pipeline.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/bcu_bu_ug_v6_pipeline.py) | **Implemented** | 182 verified target records (79 BCU, 103 BU), 97 Within Karnataka (WK) segregated, OCR doubling fixed, homonym collision handling. |
| **Configuration & Secrets** | [`.env.example`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/.env.example), [`.env`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/.env) | **Implemented** | Fully documented parameters for `PUBLIC_BASE_URL`, `ADMIN_API_KEY`, SMTP, and SMS gateways. |

---

## 2. Granular Module Audits

### 2.1 Web Application: `lead_acquisition/app.py`
- **Public Registration UI (`/register`, `/`):**
  - Modern, responsive web portal capturing Student Name, University, College Name, Degree, Expected Graduation Year, Personal Email, Mobile Number, and Career Masterclass Interest.
  - Implements autocomplete via `<datalist id="college_options">` populated dynamically from the 484 college master.
  - Features statutory notice under DPDP Act 2023.
  - Separate, unchecked affirmative consent checkboxes for Email communications and Phone/WhatsApp communications.
- **Abuse & Duplicate Protection:**
  - Implements client IP sliding-window rate limiting (max 10 requests per 60 seconds) to prevent bot flooding.
  - Implements duplicate detection on `email` and normalized `mobile_number`: if an active record already exists, updates preferences without creating duplicate identity spam.
- **Administrative Endpoint Authentication:**
  - Secured endpoints: `/admin/leads`, `/admin/export-csv`, `/admin/outreach/preview`, `/admin/outreach/dispatch`.
  - Requires `ADMIN_API_KEY` validated via HTTP Header `X-Admin-API-Key` or query parameter `?api_key=`. Unauthorized requests receive HTTP 401.
- **DPDP Act Section 12 Data Erasure (`/api/delete-lead`):**
  - Allows Data Principals to exercise statutory right to erasure. Permanently redacts personal identifiers (`[DELETED_PER_DPDP_SECTION_12]`, `erased@dpdp.erased`, `[ERASED]`), sets `opt_out_status = 'erased_deleted'`, and records a suppression tombstone in `opt_outs`.

### 2.2 Contact Verification: `lead_acquisition/contact_verification.py`
- **Email Verification Lifecycle:**
  - Cryptographically secure single-use URL-safe tokens (32 bytes).
  - Real SMTP transmission logic implemented using `smtplib.SMTP` / `smtplib.SMTP_SSL` with TLS, login authentication, and MIME multipart composition.
  - When SMTP credentials are unconfigured, operates in documented development mode, logging tokens to the database with `result_status = 'pending_verification_unverified'`.
  - Verification endpoint `/verify-email?token=...` transitions lead to `verified_token_confirmed`.
- **SMS / WhatsApp OTP Lifecycle:**
  - Cryptographically secure 6-digit numeric OTPs.
  - Real HTTP POST gateway transmission logic implemented for live SMS providers.
  - When SMS credentials are unconfigured, operates safely in development mode without fabricating carrier delivery.
  - Verification endpoint `/api/verify-otp` enforces a 5-attempt limit and transitions lead to `verified_otp_confirmed`.
- **Durable Token Persistence:**
  - In addition to in-memory caching, tokens and OTPs are persisted in SQLite table `verification_tokens` in `data/leads.db`, ensuring verification links survive server restarts and process recycling.

### 2.3 Institutional Discovery: `lead_acquisition/college_discovery.py`
- Sourced from official university gazettes:
  - **Bangalore University (BU):** 294 colleges from official 2025-26 affiliated colleges directory PDF (`media_to_upload1775563328.pdf`).
  - **Bengaluru City University (BCU):** 190 colleges from official 2025-26 notification PDF (`news_ans-1776327342_159.pdf`).
- Corrected syntactic bug where unassigned BCU college codes resulted in `principal.nan@karnataka.gov.in`.
- Identified that source PDFs publish official affiliation, address, taluk, management type, and AISHE codes, but **do not publish direct college office landlines, college emails, websites, or placement officer contacts**. Central university registrar numbers (`080-23214000` for BU, `080-22961016` for BCU) and domain slugs are heuristic.
- Emitted [`college_master_audited.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/college_master_audited.csv) and [`unresolved_college_contacts.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/unresolved_college_contacts.csv) to document unverified contact fields without fabricating data.

### 2.4 College Outreach: `lead_acquisition/college_outreach.py`
- Structured queue of 484 institutional outreach items in [`college_outreach_queue.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/college_outreach_queue.csv).
- Enhanced schema with 20 columns:
  - `outreach_id`, `university`, `college_name`, `official_email`, `tpo_contact_page`, `source_url`, `outreach_status`, `draft_subject`, `draft_message`, `registration_link`, `created_at`, `college_code`, `delivery_status`, `reply_status`, `follow_up_date`, `sent_at`, `campaign_id`, `qr_code_link`, `registered_leads_count`, `verified_leads_count`.
- **Public Domain Enforcement:**
  - `registration_link` and `qr_code_link` use `PUBLIC_BASE_URL` (e.g. `https://admissions.educationinitiative.org.in`), strictly excluding `127.0.0.1` and `localhost` from student-facing links.
- **Review-Before-Send Gate:**
  - `outreach_status` defaults strictly to `DRAFT_REVIEWABLE_OPERATOR_APPROVAL_REQUIRED`.
  - Dispatch requires explicit `approve=True` and configured SMTP credentials. Automated mass emailing is prohibited.
- **Draft Preview & Metric Aggregation:**
  - Implemented `preview_college_outreach()` for operator review.
  - Implemented `update_outreach_queue_metrics()` to dynamically aggregate registrations and verified leads by college.

---

## 3. Lead Database Audit & Current Metrics

The active lead database is stored in SQLite at [`data/leads.db`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/data/leads.db) and exported to [`output/student_opt_in_leads.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/student_opt_in_leads.csv).

### Current Database Metrics

| Dimension / Metric | Current Value | Provenance & Operational State |
|---|---|---|
| **Total Student Registrations** | **0** | Clean production state; waiting for live inbound registrations |
| **BCU Registrations** | **0** | Filtered by university affiliation |
| **BU Registrations** | **0** | Filtered by university affiliation |
| **Pending Email Verification** | **0** | Awaiting student link clicks |
| **Verified Email Leads** | **0** | Confirmed via cryptographic token |
| **Pending Phone Verification** | **0** | Awaiting student OTP submission |
| **Verified Phone Leads** | **0** | Confirmed via 6-digit OTP |
| **Email Communication Consent Granted** | **0** | Affirmative opt-in checkbox |
| **SMS/WhatsApp Consent Granted** | **0** | Affirmative opt-in checkbox |
| **Opt-Outs Suppressed** | **0** | Tracked in `opt_outs` table |
| **Duplicate Records Collapsed** | **0** | Collapsed by matching email/phone |
| **Rejected / Quarantined Imports** | **0** | Tracked in `authorized_contact_import_audit.csv` |

> [!IMPORTANT]
> **Zero Contact Fabrication Guarantee:**  
> The system strictly enforces that no contact is described or counted as verified unless a genuine verification event occurred. The 182 public academic candidate records extracted from PG merit lists are maintained strictly in [`output/academic_records.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/academic_records.csv) and [`output/undergraduate_v6/public_undergraduate_records.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/undergraduate_v6/public_undergraduate_records.csv). They are not merged into the student lead database or claimed as a comprehensive student census.
