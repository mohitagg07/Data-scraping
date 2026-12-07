# BCU + Bangalore University: Feature Audit & Gap Analysis

**Audit Date:** 2026-10-31  
**Scope:** Functional Gap Analysis, Missing Features, External Credentials & Roadmap  

---

## 1. Feature Status Inventory

### 1.1 Implemented & Completed Features (In This Phase)

| Feature | Location | Status | Details |
|---|---|---|---|
| **Admin API Authentication** | [`lead_acquisition/app.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/lead_acquisition/app.py#L58-L70) | **Completed** | Secured `/admin/leads`, `/admin/export-csv`, and `/admin/outreach/*` using `ADMIN_API_KEY` with HTTP 401 enforcement. |
| **Non-Localhost Public QR URLs** | [`lead_acquisition/app.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/lead_acquisition/app.py#L653-L678) | **Completed** | Public domain enforcement on student-facing QR codes. Localhost strictly excluded unless explicitly overridden. |
| **Live SMTP Transmission Logic** | [`lead_acquisition/contact_verification.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/lead_acquisition/contact_verification.py#L116-L175) | **Completed** | Full `smtplib.SMTP`/`SMTP_SSL` dispatch with TLS, login auth, and multipart HTML/text verification emails. |
| **Live SMS Gateway Dispatch Logic** | [`lead_acquisition/contact_verification.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/lead_acquisition/contact_verification.py#L187-L236) | **Completed** | Live HTTP POST dispatch to configured SMS/WhatsApp gateway. |
| **Persistent Token & OTP Storage** | [`lead_acquisition/contact_verification.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/lead_acquisition/contact_verification.py#L22-L46) | **Completed** | Durable SQLite table `verification_tokens` in `data/leads.db` ensuring tokens survive server restarts. |
| **Rate Limiting & Duplicate Protection** | [`lead_acquisition/app.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/lead_acquisition/app.py#L42-L55) | **Completed** | Sliding-window IP rate limiting (10 req/min) and duplicate lead collision check preventing duplicate identity entries. |
| **DPDP Section 12 Data Erasure** | [`lead_acquisition/app.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/lead_acquisition/app.py#L614-L651) | **Completed** | Endpoint `/api/delete-lead` permanently redacts personal identifiers and records suppression tombstones. |
| **College Autocomplete Datalist** | [`lead_acquisition/app.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/lead_acquisition/app.py#L72-L86) | **Completed** | Form includes `<datalist id="college_options">` dynamically populated from the 484 college master. |
| **College Master Email Bug Fix** | [`lead_acquisition/college_discovery.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/lead_acquisition/college_discovery.py#L244-L265) | **Completed** | Fixed pandas NaN string bug; eliminated all occurrences of `principal.nan@karnataka.gov.in`. |
| **Audited College Contacts Segregation** | [`output/college_master_audited.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/college_master_audited.csv) | **Completed** | Confirmed affiliation attributes separated from unverified direct contact endpoints. Emitted `unresolved_college_contacts.csv`. |
| **Outreach Tracking & Delivery Status** | [`lead_acquisition/college_outreach.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/lead_acquisition/college_outreach.py) | **Completed** | 20-column outreach queue with `delivery_status`, `reply_status`, `follow_up_date`, `sent_at`, QR links, and lead counts. |
| **Outreach Preview & Controlled Dispatch** | [`lead_acquisition/college_outreach.py`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/lead_acquisition/college_outreach.py#L125-L188) | **Completed** | Endpoints `/admin/outreach/preview` and `/admin/outreach/dispatch` with review-before-send approval gates. |

---

## 2. External Dependencies Pending Configuration

These features are fully implemented in code but require the operator to insert active credentials or infrastructure settings:

1. **Production SMTP Service Provider Credentials:**
   - *Requirement:* A live transaction email service (e.g., SendGrid, AWS SES, Postmark, or Google Workspace SMTP).
   - *Current State:* Unconfigured in `.env`.
   - *Behavior When Unconfigured:* Safely operates in development mode, logging verification tokens to SQLite without failing or making false verification claims.
2. **Production SMS / WhatsApp Gateway Credentials:**
   - *Requirement:* A licensed telecom SMS provider in India (e.g., Textlocal, Kaleyra, MSG91, Twilio).
   - *Current State:* Unconfigured in `.env`.
   - *Behavior When Unconfigured:* Safely operates in development mode, logging 6-digit OTPs to SQLite without fabricating carrier delivery.
3. **Public Domain DNS Record & SSL Certificate:**
   - *Requirement:* A public domain (e.g., `admissions.yourinstitution.org.in`) pointing to the production server with a valid SSL/TLS certificate.
   - *Current State:* Configured to default production placeholder `https://admissions.educationinitiative.org.in`. Must be pointed to your live domain before deploying physical posters with QR codes.

---

## 3. Upstream Data Gaps in Source Documents

1. **Direct College Office Landlines & Emails:**
   - *Findings:* The official university affiliation gazettes (`media_to_upload1775563328.pdf` from BU and `news_ans-1776327342_159.pdf` from BCU) establish college codes, college names, addresses, taluks, management types, and AISHE codes. **They do not publish direct college office phone numbers, personal email addresses of principals, or direct placement cell URLs.**
   - *Mitigation:* The system strictly separates confirmed institutional attributes from unverified direct contact endpoints in [`college_master_audited.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/college_master_audited.csv) and [`unresolved_college_contacts.csv`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/unresolved_college_contacts.csv). Direct college outreach should be verified via physical visits, college website crawls, or direct MoU engagements.
2. **Public Student Contacts Unavailable on University Websites:**
   - *Findings:* Official university merit lists publish rank, candidate name, application number, and previous degree, but **never publish personal student mobile numbers or Gmail addresses** due to UGC privacy regulations.
   - *Mitigation:* The opt-in student web portal (`/register`) and college outreach pipeline (`/admin/outreach/*`) provide the only 100% compliant and defensible route to acquire real student contacts under India's DPDP Act, 2023.

---

## 4. Recommended Future Roadmap

1. **CRM Webhook Integrations:**
   - Real-time webhook dispatch on email/phone verification to sync newly confirmed leads directly into HubSpot, Salesforce, or LeadSquared.
2. **TRAI National Customer Preference Register (NCPR) API:**
   - Automated scrub against the Indian Do-Not-Call (DND) registry before telecalling students who consented to phone communications.
3. **Multi-Tenant Placement Officer Portal:**
   - Dedicated dashboard for College TPOs to view voluntary student registrations from their specific college.
