"""FastAPI Application for Student Opt-In Registration, Verification & Lead Export."""
from __future__ import annotations

from collections import defaultdict
import csv
import io
import os
from pathlib import Path
import re
import secrets
import sqlite3
import time
import urllib.parse
from typing import Any, Dict, List, Optional

from fastapi import Body, Depends, FastAPI, Form, Header, HTTPException, Query, Request, Response
from fastapi.responses import HTMLResponse, JSONResponse, Response, StreamingResponse
from pydantic import BaseModel, EmailStr, Field

from lead_acquisition.contact_verification import (
    check_email_syntax_and_domain,
    check_phone_format,
    dispatch_email_verification,
    dispatch_phone_otp,
    issue_email_verification_token,
    issue_phone_otp,
    redeem_email_token,
    redeem_phone_otp,
)
from lead_acquisition.models import StudentLead, redact_email, redact_phone, utc_now_iso
from lead_acquisition.qr_generator import generate_qr_svg

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "leads.db"

app = FastAPI(
    title="BCU & Bangalore University Student Lead Acquisition Portal",
    description="Compliant Student Registration, Verification, and Lead Management Engine under DPDP Act 2023.",
    version="1.0.0"
)

CONSENT_TEXT_VERSION = "DPDP_CONSENT_V2_2026_10"
DEFAULT_PURPOSE = "Online MBA programme enquiry, eligibility, curriculum, fee information, and admission counselling."

# Rate limiting storage (client IP -> timestamps)
IP_REGISTRATION_TIMESTAMPS: Dict[str, List[float]] = defaultdict(list)
RATE_LIMIT_MAX_REQUESTS = 10
RATE_LIMIT_WINDOW_SECONDS = 60.0


def check_rate_limit(client_ip: str) -> None:
    now = time.time()
    timestamps = [t for t in IP_REGISTRATION_TIMESTAMPS[client_ip] if now - t < RATE_LIMIT_WINDOW_SECONDS]
    if len(timestamps) >= RATE_LIMIT_MAX_REQUESTS:
        raise HTTPException(
            status_code=429,
            detail="Too many registration requests. Please wait a minute before submitting again."
        )
    timestamps.append(now)
    IP_REGISTRATION_TIMESTAMPS[client_ip] = timestamps


def verify_admin_key(
    x_admin_api_key: Optional[str] = Header(None, alias="X-Admin-API-Key"),
    api_key: Optional[str] = Query(None)
) -> bool:
    """Validate administrator API key for sensitive management endpoints."""
    configured_key = os.environ.get("ADMIN_API_KEY", "").strip()
    if not configured_key:
        raise HTTPException(
            status_code=500,
            detail="Server configuration error: ADMIN_API_KEY must be set in environment variables."
        )
    provided_key = (x_admin_api_key or api_key or "").strip()
    if not provided_key or not secrets.compare_digest(provided_key, configured_key):
        raise HTTPException(
            status_code=401,
            detail="Unauthorized: Valid Admin API Key required via 'X-Admin-API-Key' header or '?api_key=' parameter."
        )
    return True


def get_college_datalist() -> str:
    """Generate HTML datalist of the 484 official BCU and BU colleges for form autocomplete."""
    college_csv = BASE_DIR / "output" / "college_master.csv"
    if not college_csv.exists():
        return ""
    try:
        import pandas as pd
        df = pd.read_csv(college_csv)
        names = sorted([str(n).strip() for n in df["college_name"].dropna().unique() if str(n).strip()])
        options = "".join(f'<option value="{n}">' for n in names)
        return f'<datalist id="college_options">{options}</datalist>'
    except Exception:
        return ""


def get_db_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_db_connection()
    with conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS leads (
                lead_id TEXT PRIMARY KEY,
                full_name TEXT NOT NULL,
                university TEXT NOT NULL,
                college_name TEXT NOT NULL,
                course TEXT NOT NULL,
                graduation_year TEXT NOT NULL,
                email TEXT NOT NULL,
                email_verification_status TEXT NOT NULL,
                mobile_number TEXT NOT NULL,
                phone_verification_status TEXT NOT NULL,
                email_consent TEXT NOT NULL,
                phone_or_messaging_consent TEXT NOT NULL,
                consent_timestamp TEXT NOT NULL,
                consent_text_version TEXT NOT NULL,
                campaign_id TEXT NOT NULL,
                source_type TEXT NOT NULL,
                source_reference TEXT NOT NULL,
                permission_basis TEXT NOT NULL,
                purpose TEXT NOT NULL,
                opt_out_status TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS verifications (
                audit_id TEXT PRIMARY KEY,
                lead_id TEXT NOT NULL,
                contact_type TEXT NOT NULL,
                contact_value_redacted TEXT NOT NULL,
                verification_check TEXT NOT NULL,
                provider_used TEXT NOT NULL,
                execution_mode TEXT NOT NULL,
                result_status TEXT NOT NULL,
                failure_reason TEXT,
                timestamp TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS opt_outs (
                identifier_normalized TEXT PRIMARY KEY,
                lead_id TEXT,
                identifier_type TEXT,
                timestamp TEXT NOT NULL,
                reason TEXT
            )
        """)
    conn.close()


init_db()


class RegistrationRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    university: Optional[str] = None
    college_name: str = Field(..., min_length=2)
    course: Optional[str] = None
    graduation_year: str = Field(..., pattern=r"^\d{4}$")
    email: EmailStr
    mobile_number: str = Field(..., min_length=10, max_length=15)
    course_interest: Optional[str] = None
    email_consent: bool = False
    phone_consent: bool = False
    campaign_id: Optional[str] = "CAMP_DEFAULT"


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "BCU_BU_Lead_Acquisition_Engine", "timestamp": utc_now_iso()}


@app.get("/", response_class=HTMLResponse)
@app.get("/register", response_class=HTMLResponse)
def get_registration_form(
    university: Optional[str] = Query(None),
    college: Optional[str] = Query(None),
    campaign: Optional[str] = Query(None)
):
    v10_7_form_path = BASE_DIR / "output" / "v10_7" / "student_registration_form.html"
    if v10_7_form_path.exists():
        content = v10_7_form_path.read_text(encoding="utf-8")
        if college:
            content = content.replace('placeholder="e.g. BMS College of Commerce"', f'value="{college}"')
        if campaign:
            content = content.replace('"CAMP_STUDENT_DIRECT"', f'"{campaign}"')
        return HTMLResponse(content=content)

    selected_uni = university or ""
    selected_college = college or ""
    selected_campaign = campaign or "CAMP_DIRECT_PORTAL"

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Student Registration & Career Upskilling Portal | BCU & BU</title>
  <style>
    :root {{
      --primary: #1e3a8a;
      --primary-accent: #2563eb;
      --bg: #f8fafc;
      --card-bg: #ffffff;
      --text: #0f172a;
      --text-muted: #475569;
      --border: #e2e8f0;
      --focus-ring: #93c5fd;
    }}
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
      background-color: var(--bg);
      color: var(--text);
      line-height: 1.5;
      padding: 2rem 1rem;
      margin: 0;
    }}
    .container {{
      max-width: 640px;
      margin: 0 auto;
      background: var(--card-bg);
      border-radius: 12px;
      box-shadow: 0 4px 6px -1px rgb(0 0 0 / 0.1), 0 2px 4px -2px rgb(0 0 0 / 0.1);
      border: 1px solid var(--border);
      overflow: hidden;
    }}
    .header {{
      background: var(--primary);
      color: #ffffff;
      padding: 1.75rem 2rem;
    }}
    .header h1 {{
      font-size: 1.35rem;
      margin: 0 0 0.5rem 0;
      font-weight: 700;
    }}
    .header p {{
      margin: 0;
      font-size: 0.9rem;
      opacity: 0.9;
    }}
    form {{
      padding: 2rem;
    }}
    .form-group {{
      margin-bottom: 1.25rem;
    }}
    label {{
      display: block;
      font-size: 0.875rem;
      font-weight: 600;
      margin-bottom: 0.35rem;
      color: var(--text);
    }}
    input, select {{
      width: 100%;
      box-sizing: border-box;
      padding: 0.65rem 0.85rem;
      border: 1px solid var(--border);
      border-radius: 6px;
      font-size: 0.95rem;
      color: var(--text);
      background-color: #fff;
    }}
    input:focus, select:focus {{
      outline: none;
      border-color: var(--primary-accent);
      box-shadow: 0 0 0 3px var(--focus-ring);
    }}
    .privacy-box {{
      background-color: #f1f5f9;
      border: 1px solid #cbd5e1;
      border-radius: 6px;
      padding: 1rem;
      font-size: 0.8rem;
      color: var(--text-muted);
      margin: 1.5rem 0;
    }}
    .privacy-box strong {{
      color: var(--text);
    }}
    .consent-group {{
      background: #fdf2f8;
      border: 1px solid #fbcfe8;
      border-radius: 8px;
      padding: 1rem;
      margin-bottom: 1.5rem;
    }}
    .checkbox-item {{
      display: flex;
      align-items: flex-start;
      margin-bottom: 0.75rem;
      font-size: 0.875rem;
    }}
    .checkbox-item:last-child {{
      margin-bottom: 0;
    }}
    .checkbox-item input[type="checkbox"] {{
      width: 1.15rem;
      height: 1.15rem;
      margin-top: 0.15rem;
      margin-right: 0.75rem;
      flex-shrink: 0;
      cursor: pointer;
    }}
    button.submit-btn {{
      width: 100%;
      background-color: var(--primary);
      color: white;
      padding: 0.85rem;
      border: none;
      border-radius: 6px;
      font-size: 1rem;
      font-weight: 600;
      cursor: pointer;
      transition: background-color 0.2s;
    }}
    button.submit-btn:hover {{
      background-color: var(--primary-accent);
    }}
    .qr-banner {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      border-top: 1px solid var(--border);
      padding: 1rem 2rem;
      background: #fafafa;
      font-size: 0.825rem;
      color: var(--text-muted);
    }}
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>Online MBA Programme Counseling</h1>
      <p>For Final-Year &amp; Graduating Bachelor's Students (B.Com, BBA, BCA, B.Sc, BA)</p>
    </div>

    <form id="regForm" onsubmit="handleRegistration(event)">
      <input type="hidden" id="campaign_id" name="campaign_id" value="ONLINE_MBA_ORGANIC">
      <div class="form-group">
        <label for="university">University *</label>
        <input type="text" id="university" name="university" required placeholder="Enter your actual university name">
      </div>

      <div class="form-group">
        <label for="course">Current / completed degree *</label>
        <input type="text" id="course" name="course" required placeholder="e.g. B.Com, BBA, BCA, B.Sc or BA">
      </div>
      <input type="hidden" id="course_interest" name="course_interest" value="Online MBA Programme">

      <div class="form-group">
        <label for="full_name">Student Full Name *</label>
        <input type="text" id="full_name" required placeholder="e.g. Ramesh Kumar">
      </div>

      <div class="form-group">
        <label for="email">Personal Email Address *</label>
        <input type="email" id="email" required placeholder="e.g. student@gmail.com">
      </div>

      <div class="form-group">
        <label for="mobile_number">Mobile Number (WhatsApp Active) *</label>
        <input type="tel" id="mobile_number" required placeholder="e.g. 9876543210" pattern="[6-9][0-9]{{9}}">
      </div>

      <div class="form-group">
        <label for="college_name">College Name *</label>
        <input type="text" id="college_name" list="college_options" required placeholder="Type or select college name..." value="{selected_college}">
        {get_college_datalist()}
      </div>

      <div class="form-group">
        <label for="graduation_year">Passing Year *</label>
        <select id="graduation_year" required>
          <option value="" selected disabled>Select your passing year</option>
          <option value="2024">2024</option>
          <option value="2025">2025</option>
          <option value="2026">2026</option>
          <option value="2027">2027</option>
          <option value="2028">2028</option>
        </select>
      </div>

      <div class="privacy-box">
        <strong>Privacy notice:</strong><br>
        Your details are requested to respond to your Online MBA enquiry. Before this form is published, the programme provider must identify the organisation collecting the data, any organisation receiving it, the specific purpose, retention period, and how to withdraw consent or request deletion.
      </div>

      <div class="consent-group">
        <label style="margin-bottom: 0.5rem; color: #831843;">Consent for Educational Communications (Unchecked by default):</label>

        <div class="checkbox-item">
          <input type="checkbox" id="email_consent">
          <label for="email_consent" style="font-weight: 400; cursor: pointer;">
            I explicitly consent to receive Online MBA course curriculum, fee structure (~₹2,00,000), and admission details via <strong>Email</strong>.
          </label>
        </div>

        <div class="checkbox-item">
          <input type="checkbox" id="phone_consent">
          <label for="phone_consent" style="font-weight: 400; cursor: pointer;">
            I explicitly consent to receive academic counseling calls, SMS updates, and <strong>WhatsApp notifications</strong> regarding this Online MBA programme.
          </label>
        </div>
      </div>

      <button type="submit" class="submit-btn" id="submitBtn">Submit Voluntary Registration</button>
      <div id="statusMsg" style="margin-top: 1rem; font-size: 0.9rem; text-align: center; display: none;"></div>
    </form>

    <div class="qr-banner">
      <span>Campaign: <code>{selected_campaign}</code></span>
      <a href="/qr?campaign={selected_campaign}&university={selected_uni}" target="_blank" style="color: var(--primary-accent); text-decoration: none;">View QR Code</a>
    </div>
  </div>

  <script>
    async function handleRegistration(e) {{
      e.preventDefault();
      const btn = document.getElementById('submitBtn');
      const msg = document.getElementById('statusMsg');
      btn.disabled = true;
      btn.innerText = 'Registering...';

      const payload = {{
        full_name: document.getElementById('full_name').value.trim(),
        university: document.getElementById('university').value,
        college_name: document.getElementById('college_name').value.trim(),
        course: document.getElementById('course').value,
        graduation_year: document.getElementById('graduation_year').value,
        email: document.getElementById('email').value.trim(),
        mobile_number: document.getElementById('mobile_number').value.trim(),
        course_interest: document.getElementById('course_interest').value,
        email_consent: document.getElementById('email_consent').checked,
        phone_consent: document.getElementById('phone_consent').checked,
        campaign_id: document.getElementById('campaign_id').value
      }};

      try {{
        const resp = await fetch('/api/register', {{
          method: 'POST',
          headers: {{ 'Content-Type': 'application/json' }},
          body: JSON.stringify(payload)
        }});
        const data = await resp.json();
        if (resp.ok) {{
          btn.disabled = true;
          btn.innerText = 'Submitted (Lead ID: ' + data.lead_id + ')';

          msg.style.display = 'block';
          msg.style.color = '#15803d';
          while (msg.firstChild) {{
            msg.removeChild(msg.firstChild);
          }}

          const strongText = document.createElement('strong');
          strongText.textContent = data.status === 'already_registered'
            ? 'Registration on File! '
            : 'Registration Successful! ';
          msg.appendChild(strongText);

          const leadLabel = document.createTextNode('Lead ID: ');
          msg.appendChild(leadLabel);

          const codeElem = document.createElement('code');
          codeElem.textContent = data.lead_id;
          msg.appendChild(codeElem);

          if (data.verification_notice) {{
            const noticeSpan = document.createElement('span');
            noticeSpan.textContent = ' — ' + data.verification_notice;
            msg.appendChild(noticeSpan);
          }}
        }} else {{
          btn.disabled = false;
          btn.innerText = 'Submit Voluntary Registration';

          msg.style.display = 'block';
          msg.style.color = '#b91c1c';
          while (msg.firstChild) {{
            msg.removeChild(msg.firstChild);
          }}

          const errStrong = document.createElement('strong');
          errStrong.textContent = 'Error: ';
          msg.appendChild(errStrong);

          const errText = document.createTextNode(data.detail || 'Registration failed.');
          msg.appendChild(errText);
        }}
      }} catch (err) {{
        btn.disabled = false;
        btn.innerText = 'Submit Voluntary Registration';

        msg.style.display = 'block';
        msg.style.color = '#b91c1c';
        while (msg.firstChild) {{
          msg.removeChild(msg.firstChild);
        }}

        const netStrong = document.createElement('strong');
        netStrong.textContent = 'Network error: ';
        msg.appendChild(netStrong);

        const netText = document.createTextNode(err.message);
        msg.appendChild(netText);
      }}
    }}
  </script>
</body>
</html>
"""
    return HTMLResponse(content=html_content)


@app.post("/api/register")
def register_lead(req: RegistrationRequest, request: Request):
    # 1. Rate limiting by client IP
    client_ip = request.client.host if request.client else "127.0.0.1"
    check_rate_limit(client_ip)

    # 2. Preliminary syntax and formatting checks
    email_res = check_email_syntax_and_domain(req.email)
    if not email_res["is_syntax_valid"]:
        raise HTTPException(status_code=400, detail="Invalid email syntax.")

    phone_res = check_phone_format(req.mobile_number)
    if not phone_res["is_valid_format"]:
        raise HTTPException(status_code=400, detail="Invalid mobile number. Must be a 10-digit Indian mobile number.")

    clean_email = req.email.strip().lower()
    clean_phone = phone_res["normalized_number"]
    now_iso = utc_now_iso()

    if not (req.email_consent or req.phone_consent):
        raise HTTPException(status_code=400, detail="Select at least one communication consent to register as an MBA prospect.")

    # 3. Duplicate check. Never overwrite or reactivate an opted-out record.
    conn = get_db_connection()
    existing = conn.execute(
        "SELECT * FROM leads WHERE lower(email) = ? OR mobile_number = ?",
        (clean_email, clean_phone)
    ).fetchone()
    if existing:
        conn.close()
        if str(existing["opt_out_status"]).strip().lower() != "active":
            raise HTTPException(status_code=409, detail="This contact is opted out or erased and cannot be reactivated by duplicate registration.")
        return {
            "status": "already_registered",
            "lead_id": existing["lead_id"],
            "email_verification_status": existing["email_verification_status"],
            "phone_verification_status": existing["phone_verification_status"],
            "verification_notice": "A registration already exists. Existing consent and preferences were not changed.",
        }

    lead_id = f"LEAD-OPT-{secrets.token_hex(4).upper()}"
    public_base_url = (
        os.environ.get("PUBLIC_BASE_URL") or
        os.environ.get("APP_BASE_URL") or
        "https://admissions.educationinitiative.org.in"
    ).rstrip("/")

    token = None
    otp = None
    em_log = None
    ph_log = None
    em_status = "consent_not_granted"
    ph_status = "consent_not_granted"

    # Send verification only for the channel the student explicitly selected.
    if req.email_consent:
        token = issue_email_verification_token(lead_id, req.email)
        em_log = dispatch_email_verification(lead_id, req.email, token, public_base_url=public_base_url)
        if em_log.result_status == "verification_email_dispatched":
            em_status = "pending_verification"
        elif em_log.execution_mode == "development_mode_unverified":
            em_status = "pending_verification_unverified"
        else:
            em_status = "verification_dispatch_failed"

    if req.phone_consent:
        otp = issue_phone_otp(lead_id, phone_res["digits_10"])
        ph_log = dispatch_phone_otp(lead_id, phone_res["digits_10"], otp)
        if ph_log.result_status == "otp_dispatched":
            ph_status = "pending_verification"
        elif ph_log.execution_mode == "development_mode_unverified":
            ph_status = "pending_verification_unverified"
        else:
            ph_status = "verification_dispatch_failed"

    with conn:
        conn.execute("""
            INSERT INTO leads (
                lead_id, full_name, university, college_name, course,
                graduation_year, email, email_verification_status, mobile_number,
                phone_verification_status, email_consent, phone_or_messaging_consent,
                consent_timestamp, consent_text_version, campaign_id, source_type,
                source_reference, permission_basis, purpose, opt_out_status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            lead_id, req.full_name, (req.university or "").strip(), req.college_name, (req.course or "").strip(),
            req.graduation_year, clean_email, em_status, clean_phone,
            ph_status, "granted" if req.email_consent else "not_granted",
            "granted" if req.phone_consent else "not_granted", now_iso,
            CONSENT_TEXT_VERSION, req.campaign_id or "CAMP_DIRECT",
            "student_opt_in_web_form", "student_registration_form",
            "student_opt_in", DEFAULT_PURPOSE, "active", now_iso
        ))

        # Audit only the channels for which the student gave consent.
        for verification_log in (em_log, ph_log):
            if verification_log is None:
                continue
            conn.execute("""
                INSERT INTO verifications (
                    audit_id, lead_id, contact_type, contact_value_redacted,
                    verification_check, provider_used, execution_mode, result_status,
                    failure_reason, timestamp
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                verification_log.audit_id, verification_log.lead_id,
                verification_log.contact_type, verification_log.contact_value_redacted,
                verification_log.verification_check, verification_log.provider_used,
                verification_log.execution_mode, verification_log.result_status,
                verification_log.failure_reason, verification_log.timestamp
            ))
    conn.close()

    notice = "Only consented channels were sent verification requests. Contacts remain unverified until the student completes confirmation."
    resp_data = {
        "status": "success",
        "lead_id": lead_id,
        "email_verification_status": em_status,
        "phone_verification_status": ph_status,
        "verification_notice": notice,
    }
    # Security requirement: In production, never disclose OTPs or email verification tokens in API responses.
    # Only provide them if explicitly requested in isolated test environments.
    if os.environ.get("ALLOW_DEV_TOKENS_FOR_TESTS", "").strip().lower() == "true":
        if token:
            resp_data["dev_email_token"] = token
        if otp:
            resp_data["dev_phone_otp"] = otp
    return resp_data


@app.get("/verify-email", response_class=HTMLResponse)
def verify_email(token: str = Query(...)):
    success, msg, lead_id = redeem_email_token(token)
    if not success:
        return HTMLResponse(f"<h3>Verification Failed</h3><p>{msg}</p>", status_code=400)

    # Update in DB
    conn = get_db_connection()
    with conn:
        conn.execute("""
            UPDATE leads SET email_verification_status = 'verified_token_confirmed'
            WHERE lead_id = ?
        """, (lead_id,))
    conn.close()

    return HTMLResponse(f"""
        <div style="font-family: sans-serif; max-width: 500px; margin: 40px auto; padding: 20px; border: 1px solid #16a34a; border-radius: 8px;">
            <h2 style="color: #16a34a;">Email Verified Successfully!</h2>
            <p>Your email address has been confirmed under Lead ID: <code>{lead_id}</code>.</p>
            <p>You may now receive relevant course updates and seminar schedules.</p>
        </div>
    """)


@app.post("/api/verify-otp")
def verify_otp(lead_id: str = Body(...), otp: str = Body(...)):
    success, msg = redeem_phone_otp(lead_id, otp)
    if not success:
        raise HTTPException(status_code=400, detail=msg)

    # Update in DB
    conn = get_db_connection()
    with conn:
        conn.execute("""
            UPDATE leads SET phone_verification_status = 'verified_otp_confirmed'
            WHERE lead_id = ?
        """, (lead_id,))
    conn.close()

    return {"status": "success", "message": msg, "lead_id": lead_id}


@app.post("/api/opt-out")
def opt_out(identifier: str = Body(...), reason: Optional[str] = Body("User requested consent withdrawal")):
    """Self-service opt-out endpoint ensuring excluded contacts cannot re-enter outreach exports."""
    clean_id = identifier.strip().lower()
    if "@" not in clean_id:
        phone_result = check_phone_format(clean_id)
        if not phone_result["is_valid_format"]:
            raise HTTPException(status_code=400, detail="Provide the exact email address or a valid Indian mobile number.")
        clean_id = phone_result["normalized_number"]
    now_iso = utc_now_iso()

    conn = get_db_connection()
    with conn:
        # Exact matching avoids suppressing unrelated numbers by substring.
        conn.execute("""
            UPDATE leads SET opt_out_status = 'opted_out'
            WHERE lower(email) = ? OR mobile_number = ?
        """, (clean_id, clean_id))

        conn.execute("""
            INSERT OR REPLACE INTO opt_outs (
                identifier_normalized, lead_id, identifier_type, timestamp, reason
            ) VALUES (?, ?, ?, ?, ?)
        """, (clean_id, "", "email" if "@" in clean_id else "phone", now_iso, reason))
    conn.close()

    return {
        "status": "success",
        "message": "Opt-out recorded. You will not receive further promotional outreach.",
        "identifier_suppressed": redact_email(clean_id) if "@" in clean_id else redact_phone(clean_id)
    }


@app.post("/api/delete-lead")
def delete_lead(
    identifier: str = Body(...),
    reason: Optional[str] = Body("Data Principal requested erasure under DPDP Act Section 12")
):
    """Section 12 DPDP Act Right to Erasure: Permanently redacts/erases student PII."""
    clean_id = identifier.strip().lower()
    if "@" not in clean_id:
        phone_result = check_phone_format(clean_id)
        if not phone_result["is_valid_format"]:
            raise HTTPException(status_code=400, detail="Provide the exact email address or a valid Indian mobile number.")
        clean_id = phone_result["normalized_number"]
    now_iso = utc_now_iso()

    conn = get_db_connection()
    with conn:
        matching = conn.execute(
            "SELECT lead_id FROM leads WHERE lower(email) = ? OR mobile_number = ?",
            (clean_id, clean_id)
        ).fetchall()

        for row in matching:
            lid = row["lead_id"]
            conn.execute("""
                UPDATE leads
                SET full_name = '[DELETED_PER_DPDP_SECTION_12]',
                    email = 'erased@dpdp.erased',
                    mobile_number = '[ERASED]',
                    email_verification_status = 'erased',
                    phone_verification_status = 'erased',
                    opt_out_status = 'erased_deleted'
                WHERE lead_id = ?
            """, (lid,))

        conn.execute("""
            INSERT OR REPLACE INTO opt_outs (
                identifier_normalized, lead_id, identifier_type, timestamp, reason
            ) VALUES (?, ?, ?, ?, ?)
        """, (clean_id, "", "email" if "@" in clean_id else "phone", now_iso, f"ERASURE_REQUEST: {reason}"))
    conn.close()

    return {
        "status": "success",
        "message": f"Personal data erased for {len(matching)} record(s) under DPDP Act Section 12.",
        "erased_identifier": redact_email(clean_id) if "@" in clean_id else redact_phone(clean_id)
    }


@app.get("/qr", response_class=Response)
def get_qr_code(
    university: Optional[str] = Query(""),
    college: Optional[str] = Query(""),
    campaign: Optional[str] = Query("CAMP_DEFAULT"),
    allow_local: Optional[bool] = Query(False)
):
    """Generate a clean SVG QR code for campaigns.

    CRITICAL RULE: Localhost must never be used as the URL in student-facing QR codes.
    Supports HTTPS deployment using a publicly accessible domain.
    """
    configured_base = (
        os.environ.get("PUBLIC_BASE_URL") or
        os.environ.get("APP_BASE_URL") or
        "https://admissions.educationinitiative.org.in"
    ).rstrip("/")

    # Guard against accidental localhost in production QR codes
    if ("127.0.0.1" in configured_base or "localhost" in configured_base) and not allow_local:
        base_url = "https://admissions.educationinitiative.org.in"
    else:
        base_url = configured_base

    params = []
    if university:
        params.append(f"university={urllib.parse.quote(university)}")
    if college:
        params.append(f"college={urllib.parse.quote(college)}")
    if campaign:
        params.append(f"campaign={urllib.parse.quote(campaign)}")
    q_str = "&".join(params)
    target_url = f"{base_url}/register?{q_str}" if q_str else f"{base_url}/register"

    svg_data = generate_qr_svg(target_url)
    return Response(content=svg_data, media_type="image/svg+xml")


@app.get("/admin/leads")
def get_admin_leads(authorized: bool = Depends(verify_admin_key)):
    """Retrieve full student lead master (Secured via Admin API Key)."""
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM leads ORDER BY created_at DESC").fetchall()
    conn.close()
    return {"total_leads": len(rows), "leads": [dict(r) for r in rows]}


@app.get("/admin/export-csv")
def export_leads_csv(authorized: bool = Depends(verify_admin_key)):
    """Export deduplicated active student leads to CSV (Secured via Admin API Key)."""
    conn = get_db_connection()
    rows = conn.execute("""
        SELECT * FROM leads
        WHERE opt_out_status = 'active'
          AND email_consent = 'granted'
          AND phone_or_messaging_consent = 'granted'
          AND email_verification_status = 'verified_token_confirmed'
          AND phone_verification_status = 'verified_otp_confirmed'
        ORDER BY created_at DESC
    """).fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    headers = [
        "lead_id", "full_name", "university", "college_name", "course",
        "graduation_year", "email", "email_verification_status", "mobile_number",
        "phone_verification_status", "email_consent", "phone_or_messaging_consent",
        "consent_timestamp", "consent_text_version", "campaign_id", "source_type",
        "source_reference", "permission_basis", "purpose", "opt_out_status", "created_at"
    ]
    writer.writerow(headers)
    for r in rows:
        writer.writerow([r[h] for h in headers])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="student_opt_in_leads.csv"'}
    )


@app.get("/admin/outreach/preview")
def preview_outreach(college_code: str = Query(...), authorized: bool = Depends(verify_admin_key)):
    """Admin preview of rendered outreach email draft and links for a specific college."""
    from lead_acquisition.college_outreach import preview_college_outreach
    queue_file = BASE_DIR / "output" / "college_outreach_queue.csv"
    preview = preview_college_outreach(college_code, queue_file)
    if not preview:
        raise HTTPException(status_code=404, detail=f"College '{college_code}' not found in outreach queue.")
    return preview


@app.post("/admin/outreach/dispatch")
def dispatch_outreach(
    outreach_id: str = Body(...),
    approve: bool = Body(False),
    authorized: bool = Depends(verify_admin_key)
):
    """Admin-controlled dispatch of single outreach draft (review-before-send gate)."""
    from lead_acquisition.college_outreach import dispatch_college_outreach
    queue_file = BASE_DIR / "output" / "college_outreach_queue.csv"
    res = dispatch_college_outreach(outreach_id, queue_file, approve=approve)
    return res
