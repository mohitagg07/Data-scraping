# BCU + Bangalore University: Production Readiness Report

**Assessment Date:** 2026-10-31  
**Target Environment:** Production Public Cloud / VPS Deployment  
**Compliance Standards:** Digital Personal Data Protection (DPDP) Act, 2023 | TRAI TCCCPR 2018  
**Production Readiness Status:** **CONDITIONAL PRODUCTION-READY (Core Logic & Security Verified; Real External Credentials & Public Domain Assignment Required for Full Live Go-Live)**

---

## 1. Production Readiness Scorecard

| Production Requirement | Status | Current Reality & Implementation Details | Next Action Required for Full Go-Live |
|---|---|---|---|
| **Public Registration Portal** | **READY** | Responsive HTML/FastAPI portal (`/register`) with statutory notice, college autocomplete datalist, and separate affirmative consent checkboxes. | Deploy on public HTTPS server. |
| **Abuse & Bot Protection** | **READY** | Client IP sliding-window rate limiting (10 req/min) and duplicate handling implemented on `/api/register`. | Configure reverse proxy (Nginx/Cloudflare) `X-Forwarded-For` header. |
| **Admin API Security** | **READY** | Administrative endpoints (`/admin/*`) secured via `ADMIN_API_KEY` with HTTP 401 enforcement. | Update default `ADMIN_API_KEY` to a high-entropy production secret in `.env`. |
| **DPDP Compliance & Erasure** | **READY** | Self-service opt-out (`/api/opt-out`) and Section 12 erasure (`/api/delete-lead`) with permanent redaction and tombstone tracking. | Operational and tested. |
| **Email Verification (SMTP)** | **CODE READY / CREDENTIALS PENDING** | Full `smtplib.SMTP`/`SMTP_SSL` live dispatch implemented with MIME multipart HTML/text. Operates in documented development mode when unconfigured. | Populate `SMTP_HOST`, `SMTP_USER`, `SMTP_PASS` in `.env`. |
| **SMS/WhatsApp OTP Gateway** | **CODE READY / CREDENTIALS PENDING** | Full HTTP POST gateway dispatch implemented. Operates safely in development mode when unconfigured without fabricating carrier delivery. | Populate `SMS_GATEWAY_URL` and `SMS_API_KEY` in `.env`. |
| **Public HTTPS Domain & QR** | **CODE READY / DOMAIN PENDING** | Configurable `PUBLIC_BASE_URL` implemented. Student-facing QR codes strictly reject `127.0.0.1` and `localhost`, enforcing public HTTPS URLs. | Map DNS A/CNAME record to your server and configure SSL certificate (e.g., Let's Encrypt). |
| **College Outreach Automation** | **READY** | 484 reviewable email drafts generated with unique campaign IDs, tracking codes, QR links, draft preview, and lead count aggregation. Review-before-send gate enforced. | Placement team review of drafts prior to dispatch. |
| **Lead Database & Auditing** | **READY** | SQLite `leads.db` + 21-column CSV export with token persistence, verification audit logs, and duplicate reviews. Zero synthetic contacts. | Operational and tested. |

---

## 2. Key Production Verification Areas

### 2.1 Real vs. Simulated Verification (Zero Contact Fabrication Guarantee)
- In development mode (where SMTP or SMS credentials are omitted), the application **never simulates successful delivery or claims verified status**.
- Unverified contacts are stamped as `pending_verification_unverified` with execution mode `development_mode_unverified`.
- Verified statuses (`verified_token_confirmed` or `verified_otp_confirmed`) are strictly and exclusively assigned when a real Data Principal redeems a cryptographically issued token via `/verify-email` or inputs the valid 6-digit OTP via `/api/verify-otp`.

### 2.2 Domain Configuration & QR Code Public Access
- **Localhost Exclusion Rule:** Localhost (`127.0.0.1` or `localhost`) must never be encoded in student-facing QR codes, as students scanning from mobile phones cannot resolve localhost on the host machine.
- When generating QR codes via `/qr`, the application checks `PUBLIC_BASE_URL`. If unset or set to localhost, it automatically falls back to the configured public HTTPS domain (e.g. `https://admissions.educationinitiative.org.in`) unless `allow_local=true` is explicitly requested in developer testing.

### 2.3 Secrets Management & Administrative Authentication
- Sensitive configuration is isolated to `.env` (which is excluded from Git tracking via `.gitignore`).
- Endpoints revealing student personal data (`/admin/leads`, `/admin/export-csv`) or managing outreach dispatch (`/admin/outreach/*`) require the `ADMIN_API_KEY` passed via the `X-Admin-API-Key` HTTP header or `?api_key=` URL parameter. Requests without valid keys are blocked with HTTP 401 Unauthorized.

---

## 3. Production Deployment Step-by-Step Guide

To bring this system to 100% operational production status on a live public server:

### Step 1: Provision Server & Public Domain
1. Deploy to a Linux VPS or Windows Server with Python 3.10+.
2. Assign a public domain name (e.g. `admissions.yourcompany.org.in`).
3. Set up an SSL/TLS certificate via Certbot / Let's Encrypt.
4. Set up Nginx or Caddy as a reverse proxy passing traffic to Uvicorn at port 8000.

### Step 2: Configure Production Environment (`.env`)
Create or edit `.env` on the server:
```bash
# Web Application
APP_HOST=0.0.0.0
APP_PORT=8000
PUBLIC_BASE_URL=https://admissions.yourcompany.org.in

# Administrative Key
ADMIN_API_KEY=YOUR_SECURE_64_CHARACTER_RANDOM_SECRET

# Live SMTP Configuration
SMTP_HOST=smtp.sendgrid.net
SMTP_PORT=587
SMTP_USER=apikey
SMTP_PASS=SG.YourSendGridApiKeyHere
SMTP_FROM_EMAIL=admissions@yourcompany.org.in
SMTP_USE_TLS=true

# Live SMS / WhatsApp Gateway
SMS_GATEWAY_URL=https://api.textlocal.in/send/
SMS_API_KEY=YourTextlocalApiKeyHere
SMS_SENDER_ID=MYCAMP
```

### Step 3: Launch Production ASGI Server
On Linux:
```bash
uvicorn lead_acquisition.app:app --host 0.0.0.0 --port 8000 --workers 4
```
On Windows:
```cmd
python -m uvicorn lead_acquisition.app:app --host 0.0.0.0 --port 8000 --workers 4
```

### Step 4: Run Outreach Review & Campaign Launch
1. Inspect drafts: `output/college_outreach_queue.csv`.
2. Generate college-specific campaign posters with dynamic QR codes.
3. Review draft email in browser:
   ```
   https://admissions.yourcompany.org.in/admin/outreach/preview?college_code=A20GAV0020&api_key=YOUR_KEY
   ```
4. Controlled dispatch: approve individual outreach items via `/admin/outreach/dispatch`.
