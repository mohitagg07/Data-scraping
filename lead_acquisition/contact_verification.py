"""Contact Verification Engine for Email and Mobile Contacts.

Performs email syntax and domain checks, issues verification tokens, manages SMS/WhatsApp
OTPs, and records state transitions without fabricating verification.
"""
from __future__ import annotations

import hashlib
import logging
import os
import re
import secrets
import socket
import time
from typing import Any, Dict, Optional, Tuple

from lead_acquisition.models import VerificationLog, redact_email, redact_phone, utc_now_iso

logger = logging.getLogger(__name__)

EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")
INDIAN_MOBILE_REGEX = re.compile(r"^[6-9]\d{9}$")

COMMON_EMAIL_TYPOS = {
    "gamil.com", "gmai.com", "gmial.com", "gmil.com", "gmal.com",
    "gmaill.com", "hotnail.com", "yaho.com", "yahooo.com", "outlok.com",
}

# In-memory token and OTP cache: {token_or_lead_id: {"token": ..., "expires_at": ..., "email/phone": ...}}
EMAIL_TOKENS: Dict[str, Dict[str, Any]] = {}
PHONE_OTPS: Dict[str, Dict[str, Any]] = {}


def check_email_syntax_and_domain(email: str) -> Dict[str, Any]:
    """Perform preliminary syntax and domain validity checks."""
    raw = str(email or "").strip().lower()
    if not raw or not EMAIL_REGEX.match(raw):
        return {
            "is_syntax_valid": False,
            "domain": "",
            "has_typo_domain": False,
            "status": "invalid_syntax",
            "disclaimer": "Invalid email syntax according to RFC 5322."
        }

    domain = raw.split("@", 1)[1]
    has_typo = domain in COMMON_EMAIL_TYPOS

    # Attempt basic DNS domain resolution check
    dns_resolves = True
    try:
        socket.gethostbyname(domain)
    except Exception:
        dns_resolves = False

    return {
        "is_syntax_valid": True,
        "domain": domain,
        "has_typo_domain": has_typo,
        "dns_resolves": dns_resolves,
        "status": "syntax_valid_typo_domain" if has_typo else ("syntax_and_dns_valid" if dns_resolves else "domain_not_resolving"),
        "disclaimer": "Syntax and domain format check only; does not establish mailbox deliverability or person ownership."
    }


def check_phone_format(phone: str) -> Dict[str, Any]:
    """Check standard 10-digit Indian mobile format."""
    clean = re.sub(r"\D+", "", str(phone or ""))
    if len(clean) == 12 and clean.startswith("91"):
        clean = clean[2:]
    elif len(clean) == 11 and clean.startswith("0"):
        clean = clean[1:]

    is_valid = bool(INDIAN_MOBILE_REGEX.match(clean))
    return {
        "is_valid_format": is_valid,
        "normalized_number": f"+91{clean}" if is_valid else clean,
        "digits_10": clean if is_valid else "",
        "status": "format_valid_indian_mobile" if is_valid else "invalid_phone_format",
        "disclaimer": "Phone format check only; does not confirm active carrier status or subscriber identity without live OTP."
    }


from pathlib import Path
import smtplib
import sqlite3
import ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import json
import urllib.request
import urllib.error

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "leads.db"


def _get_token_db_connection() -> Optional[sqlite3.Connection]:
    try:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        with conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS verification_tokens (
                    token_key TEXT PRIMARY KEY,
                    lead_id TEXT NOT NULL,
                    contact_type TEXT NOT NULL,
                    contact_value TEXT NOT NULL,
                    code_value TEXT NOT NULL,
                    expires_at REAL NOT NULL,
                    attempts INTEGER DEFAULT 0,
                    redeemed INTEGER DEFAULT 0,
                    created_at TEXT NOT NULL
                )
            """)
        return conn
    except Exception as e:
        logger.debug(f"Could not connect to token database: {e}")
        return None


def issue_email_verification_token(lead_id: str, email: str, expiry_seconds: int = 86400) -> str:
    """Generate a cryptographically secure token for email verification."""
    token = secrets.token_urlsafe(32)
    clean_email = email.strip().lower()
    expires_at = time.time() + expiry_seconds

    # In-memory store
    EMAIL_TOKENS[token] = {
        "lead_id": lead_id,
        "email": clean_email,
        "expires_at": expires_at,
        "redeemed": False
    }

    # Persistent SQLite store
    conn = _get_token_db_connection()
    if conn:
        try:
            with conn:
                conn.execute("""
                    INSERT OR REPLACE INTO verification_tokens (
                        token_key, lead_id, contact_type, contact_value,
                        code_value, expires_at, attempts, redeemed, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (token, lead_id, "email", clean_email, token, expires_at, 0, 0, utc_now_iso()))
            conn.close()
        except Exception as e:
            logger.debug(f"Failed to persist email token: {e}")

    return token


def issue_phone_otp(lead_id: str, phone: str, expiry_seconds: int = 600) -> str:
    """Generate a 6-digit numeric OTP for phone verification."""
    otp = f"{secrets.randbelow(900000) + 100000}"
    expires_at = time.time() + expiry_seconds

    # In-memory store
    PHONE_OTPS[lead_id] = {
        "otp": otp,
        "phone": phone,
        "expires_at": expires_at,
        "attempts": 0,
        "verified": False
    }

    # Persistent SQLite store
    conn = _get_token_db_connection()
    if conn:
        try:
            with conn:
                conn.execute("""
                    INSERT OR REPLACE INTO verification_tokens (
                        token_key, lead_id, contact_type, contact_value,
                        code_value, expires_at, attempts, redeemed, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (f"OTP_{lead_id}", lead_id, "mobile", phone, otp, expires_at, 0, 0, utc_now_iso()))
            conn.close()
        except Exception as e:
            logger.debug(f"Failed to persist phone OTP: {e}")

    return otp


def dispatch_email_verification(lead_id: str, email: str, token: str, public_base_url: Optional[str] = None) -> VerificationLog:
    """Dispatch verification email or record unverified development mode."""
    smtp_host = os.environ.get("SMTP_HOST", "").strip()
    smtp_port_raw = os.environ.get("SMTP_PORT", "587").strip()
    smtp_user = os.environ.get("SMTP_USER", "").strip()
    smtp_pass = os.environ.get("SMTP_PASS", "").strip()
    smtp_from = os.environ.get("SMTP_FROM_EMAIL", smtp_user or "admissions@educationinitiative.org.in").strip()
    smtp_use_tls = os.environ.get("SMTP_USE_TLS", "true").strip().lower() == "true"

    redacted = redact_email(email)

    if smtp_host and smtp_user and smtp_pass:
        # Configured provider: Execute live SMTP transmission
        try:
            port = int(smtp_port_raw) if smtp_port_raw.isdigit() else 587
            base_url = (public_base_url or os.environ.get("PUBLIC_BASE_URL") or os.environ.get("APP_BASE_URL") or "https://admissions.educationinitiative.org.in").rstrip("/")
            verify_url = f"{base_url}/verify-email?token={token}"

            msg = MIMEMultipart("alternative")
            msg["Subject"] = "Verify Your Email: BCU & Bangalore University Career Counseling & Upskilling"
            msg["From"] = smtp_from
            msg["To"] = email

            text_body = (
                f"Hello,\n\n"
                f"Thank you for registering for the BCU & BU Academic Upskilling Program.\n"
                f"Your Lead ID is: {lead_id}\n\n"
                f"Please verify your email address by opening the following link:\n"
                f"{verify_url}\n\n"
                f"This link expires in 24 hours. If you did not register, please ignore this email.\n\n"
                f"Regards,\n"
                f"Academic & Career Development Directorate"
            )
            html_body = f"""<html>
            <body style="font-family: sans-serif; line-height: 1.6; color: #1e293b; max-width: 600px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #1e3a8a;">Confirm Your Voluntary Registration</h2>
                <p>Hello,</p>
                <p>Thank you for voluntarily registering for the BCU &amp; Bangalore University Career Counseling and Masterclass series.</p>
                <p><strong>Lead ID:</strong> <code>{lead_id}</code></p>
                <p style="margin: 30px 0;">
                    <a href="{verify_url}" style="background-color: #2563eb; color: #ffffff; padding: 12px 24px; text-decoration: none; border-radius: 6px; font-weight: bold; display: inline-block;">Verify My Email Address</a>
                </p>
                <p style="font-size: 0.85rem; color: #64748b;">Or copy and paste this link in your browser:<br><code>{verify_url}</code></p>
                <hr style="border: none; border-top: 1px solid #e2e8f0; margin: 20px 0;">
                <p style="font-size: 0.8rem; color: #94a3b8;">Under the Digital Personal Data Protection (DPDP) Act 2023, you retain full control of your data and can opt out at any time.</p>
            </body>
            </html>"""

            msg.attach(MIMEText(text_body, "plain"))
            msg.attach(MIMEText(html_body, "html"))

            if smtp_port_raw == "465":
                context = ssl.create_default_context()
                with smtplib.SMTP_SSL(smtp_host, port, context=context, timeout=10) as server:
                    server.login(smtp_user, smtp_pass)
                    server.sendmail(smtp_from, [email], msg.as_string())
            else:
                with smtplib.SMTP(smtp_host, port, timeout=10) as server:
                    if smtp_use_tls:
                        server.starttls()
                    server.login(smtp_user, smtp_pass)
                    server.sendmail(smtp_from, [email], msg.as_string())

            return VerificationLog(
                audit_id=f"VER-EM-{secrets.token_hex(4).upper()}",
                lead_id=lead_id,
                contact_type="email",
                contact_value_redacted=redacted,
                verification_check="smtp_dispatch",
                provider_used=f"smtp://{smtp_host}",
                execution_mode="configured_provider",
                result_status="verification_email_dispatched",
                failure_reason=""
            )
        except Exception as e:
            return VerificationLog(
                audit_id=f"VER-EM-{secrets.token_hex(4).upper()}",
                lead_id=lead_id,
                contact_type="email",
                contact_value_redacted=redacted,
                verification_check="smtp_dispatch",
                provider_used=f"smtp://{smtp_host}",
                execution_mode="configured_provider",
                result_status="failed",
                failure_reason=str(e)
            )
    else:
        # Documented development mode: Never label verified
        return VerificationLog(
            audit_id=f"VER-EM-{secrets.token_hex(4).upper()}",
            lead_id=lead_id,
            contact_type="email",
            contact_value_redacted=redacted,
            verification_check="token_generated_dev_mode",
            provider_used="none_dev_mode",
            execution_mode="development_mode_unverified",
            result_status="pending_verification_unverified",
            failure_reason="No SMTP credentials configured; token logged to development store."
        )


def dispatch_phone_otp(lead_id: str, phone: str, otp: str) -> VerificationLog:
    """Dispatch phone OTP or record unverified development mode."""
    sms_gateway = os.environ.get("SMS_GATEWAY_URL", "").strip()
    sms_key = os.environ.get("SMS_API_KEY", "").strip()
    sms_sender = os.environ.get("SMS_SENDER_ID", "EDUINI").strip()

    redacted = redact_phone(phone)

    if sms_gateway and sms_key:
        # Configured provider: Perform live HTTP gateway POST
        try:
            payload = json.dumps({
                "to": phone,
                "otp": otp,
                "sender": sms_sender,
                "message": f"Your verification code is {otp} for BCU & BU Academic Upskilling Program (Valid for 10 mins)."
            }).encode("utf-8")
            headers = {
                "Authorization": f"Bearer {sms_key}",
                "Content-Type": "application/json",
                "User-Agent": "BCU-BU-LeadPipeline/1.0"
            }
            req = urllib.request.Request(sms_gateway, data=payload, headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=8) as resp:
                if 200 <= resp.status < 300:
                    return VerificationLog(
                        audit_id=f"VER-PH-{secrets.token_hex(4).upper()}",
                        lead_id=lead_id,
                        contact_type="mobile",
                        contact_value_redacted=redacted,
                        verification_check="sms_otp_dispatch",
                        provider_used="configured_sms_gateway",
                        execution_mode="configured_provider",
                        result_status="otp_dispatched",
                        failure_reason=""
                    )
                else:
                    return VerificationLog(
                        audit_id=f"VER-PH-{secrets.token_hex(4).upper()}",
                        lead_id=lead_id,
                        contact_type="mobile",
                        contact_value_redacted=redacted,
                        verification_check="sms_otp_dispatch",
                        provider_used="configured_sms_gateway",
                        execution_mode="configured_provider",
                        result_status="failed",
                        failure_reason=f"Gateway returned HTTP {resp.status}"
                    )
        except Exception as e:
            return VerificationLog(
                audit_id=f"VER-PH-{secrets.token_hex(4).upper()}",
                lead_id=lead_id,
                contact_type="mobile",
                contact_value_redacted=redacted,
                verification_check="sms_otp_dispatch",
                provider_used="configured_sms_gateway",
                execution_mode="configured_provider",
                result_status="failed",
                failure_reason=str(e)
            )
    else:
        # Documented development mode: Never label verified
        return VerificationLog(
            audit_id=f"VER-PH-{secrets.token_hex(4).upper()}",
            lead_id=lead_id,
            contact_type="mobile",
            contact_value_redacted=redacted,
            verification_check="otp_generated_dev_mode",
            provider_used="none_dev_mode",
            execution_mode="development_mode_unverified",
            result_status="pending_verification_unverified",
            failure_reason="No SMS/WhatsApp provider configured; OTP logged to development store."
        )


def redeem_email_token(token: str) -> Tuple[bool, str, Optional[str]]:
    """Validate and redeem an email verification token."""
    # Check in-memory store first
    info = EMAIL_TOKENS.get(token)

    # If missing from memory, attempt retrieval from persistent SQLite store
    if not info:
        conn = _get_token_db_connection()
        if conn:
            row = conn.execute(
                "SELECT * FROM verification_tokens WHERE token_key = ? AND contact_type = 'email'",
                (token,)
            ).fetchone()
            conn.close()
            if row:
                info = {
                    "lead_id": row["lead_id"],
                    "email": row["contact_value"],
                    "expires_at": float(row["expires_at"]),
                    "redeemed": bool(row["redeemed"])
                }
                EMAIL_TOKENS[token] = info

    if not info:
        return False, "Invalid or non-existent token.", None
    if time.time() > info["expires_at"]:
        return False, "Token has expired.", None
    if info["redeemed"]:
        return False, "Token has already been redeemed.", None

    info["redeemed"] = True

    # Update in persistent SQLite store
    conn = _get_token_db_connection()
    if conn:
        try:
            with conn:
                conn.execute("UPDATE verification_tokens SET redeemed = 1 WHERE token_key = ?", (token,))
            conn.close()
        except Exception:
            pass

    return True, "Email address verified successfully.", info["lead_id"]


def redeem_phone_otp(lead_id: str, submitted_otp: str) -> Tuple[bool, str]:
    """Validate a submitted 6-digit phone OTP."""
    # Check in-memory store first
    info = PHONE_OTPS.get(lead_id)

    # If missing from memory, attempt retrieval from persistent SQLite store
    if not info:
        conn = _get_token_db_connection()
        if conn:
            row = conn.execute(
                "SELECT * FROM verification_tokens WHERE token_key = ? AND contact_type = 'mobile'",
                (f"OTP_{lead_id}",)
            ).fetchone()
            conn.close()
            if row:
                info = {
                    "otp": row["code_value"],
                    "phone": row["contact_value"],
                    "expires_at": float(row["expires_at"]),
                    "attempts": int(row["attempts"]),
                    "verified": bool(row["redeemed"])
                }
                PHONE_OTPS[lead_id] = info

    if not info:
        return False, "No active OTP found for this lead ID."
    if time.time() > info["expires_at"]:
        return False, "OTP has expired. Please request a new code."
    if info["attempts"] >= 5:
        return False, "Maximum verification attempts exceeded."

    info["attempts"] += 1

    # Update attempts in persistent SQLite store
    conn = _get_token_db_connection()
    if conn:
        try:
            with conn:
                conn.execute(
                    "UPDATE verification_tokens SET attempts = ? WHERE token_key = ?",
                    (info["attempts"], f"OTP_{lead_id}")
                )
            conn.close()
        except Exception:
            pass

    if submitted_otp.strip() == info["otp"]:
        info["verified"] = True
        conn = _get_token_db_connection()
        if conn:
            try:
                with conn:
                    conn.execute(
                        "UPDATE verification_tokens SET redeemed = 1 WHERE token_key = ?",
                        (f"OTP_{lead_id}",)
                    )
                conn.close()
            except Exception:
                pass
        return True, "Mobile phone number verified successfully via OTP."
    return False, "Incorrect OTP entered."
