import os
import sqlite3
from fastapi.testclient import TestClient
from lead_acquisition.app import app, get_db_connection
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

print("--- 1. Testing Environment Variables for Live SMS & SMTP ---")
smtp_host = os.environ.get("SMTP_HOST")
smtp_user = os.environ.get("SMTP_USER")
sms_url = os.environ.get("SMS_GATEWAY_URL")
sms_key = os.environ.get("SMS_API_KEY")
print(f"SMTP_HOST: {smtp_host} (Configured: {bool(smtp_host)})")
print(f"SMTP_USER: {smtp_user} (Configured: {bool(smtp_user)})")
print(f"SMS_GATEWAY_URL: {sms_url} (Configured: {bool(sms_url)})")
print(f"SMS_API_KEY: {sms_key} (Configured: {bool(sms_key)})")

print("\n--- 2. Testing Direct Token and OTP Lifecycle ---")
lead_id = "AUDIT-LEAD-001"
email = "test.student@gmail.com"
phone = "9845199999"

token = issue_email_verification_token(lead_id, email)
otp = issue_phone_otp(lead_id, phone)
print(f"Issued token: {token[:12]}... (length={len(token)})")
print(f"Issued OTP: {otp} (length={len(otp)})")

# Test dispatch
em_log = dispatch_email_verification(lead_id, email, token)
ph_log = dispatch_phone_otp(lead_id, phone, otp)
print(f"Email dispatch mode: {em_log.execution_mode}, status: {em_log.result_status}")
print(f"Phone dispatch mode: {ph_log.execution_mode}, status: {ph_log.result_status}")

# Test redemption
valid_email, email_msg, verified_lead = redeem_email_token(token)
print(f"Email redemption: valid={valid_email}, msg={email_msg}, lead={verified_lead}")

valid_otp, otp_msg = redeem_phone_otp(lead_id, otp)
print(f"Phone OTP redemption: valid={valid_otp}, msg={otp_msg}")

print("\n--- 3. Testing FastAPI Endpoints via TestClient ---")
client = TestClient(app)
health = client.get("/health")
print(f"/health status: {health.status_code}, data: {health.json()}")

test_reg = {
    "full_name": "Dhanush P",
    "university": "Bangalore University (BU)",
    "college_name": "Government First Grade College, Vijayanagar",
    "course": "Bachelor of Science (B.Sc)",
    "graduation_year": "2026",
    "email": "dhanush.p.audit@gmail.com",
    "mobile_number": "9845188888",
    "email_consent": True,
    "phone_consent": True,
    "campaign_id": "CAMP_AUDIT"
}
reg_resp = client.post("/api/register", json=test_reg)
print(f"/api/register status: {reg_resp.status_code}")
reg_data = reg_resp.json()
print("reg_data keys:", list(reg_data.keys()))
print("lead_id:", reg_data.get("lead_id"))
print("dev_phone_otp:", reg_data.get("dev_phone_otp"))
print("dev_email_token:", reg_data.get("dev_email_token")[:12] if reg_data.get("dev_email_token") else None)

# Verify OTP
v_otp_resp = client.post("/api/verify-otp", json={"lead_id": reg_data["lead_id"], "otp": reg_data["dev_phone_otp"]})
print(f"/api/verify-otp status: {v_otp_resp.status_code}, data: {v_otp_resp.json()}")

# Verify Email
v_em_resp = client.get(f"/verify-email?token={reg_data['dev_email_token']}")
print(f"/verify-email status: {v_em_resp.status_code}")
