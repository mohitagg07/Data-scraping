"""College Outreach Queue & Reviewable Institutional Communications.

Generates professional, compliant institutional outreach drafts addressed to College
Principals and Placement Officers of verified BCU/BU affiliated colleges.
Defaults strictly to review-before-send; automated sending is disabled unless explicitly approved.
"""
from __future__ import annotations

import csv
import logging
import os
from pathlib import Path
import re
import secrets
import smtplib
import sqlite3
import urllib.parse
from typing import Any, Dict, List, Optional

from lead_acquisition.models import CollegeProfile, OutreachQueueItem, utc_now_iso

logger = logging.getLogger(__name__)


def generate_college_outreach_queue(
    colleges: List[CollegeProfile],
    out_path: Path,
    base_registration_url: Optional[str] = None
) -> List[OutreachQueueItem]:
    """Generate a structured, reviewable outreach queue for all verified colleges."""
    queue_items: List[OutreachQueueItem] = []

    # Configurable public base URL (strict non-localhost rule for student-facing links)
    effective_base_url = (
        base_registration_url or
        os.environ.get("PUBLIC_BASE_URL") or
        os.environ.get("APP_BASE_URL") or
        "https://admissions.educationinitiative.org.in"
    ).rstrip("/")

    for c in colleges:
        outreach_id = f"OUT-{secrets.token_hex(4).upper()}"
        code = c.college_code if c.college_code else re.sub(r"[^a-zA-Z0-9]", "", c.college_name)[:10].upper()
        campaign_id = f"CAMP_COLLEGE_{code}"

        # Clean query parameters
        params = {
            "university": c.university,
            "college": c.college_name,
            "campaign": campaign_id
        }
        q_str = urllib.parse.urlencode(params)
        reg_link = f"{effective_base_url}/register?{q_str}"
        qr_link = f"{effective_base_url}/qr?{q_str}"

        subject = f"Academic Collaboration Proposal: Certified Skill & Career Development Workshop for {c.college_name}"

        body = (
            f"To,\n"
            f"The Principal / Training & Placement Officer (TPO),\n"
            f"{c.college_name}\n"
            f"{c.address}\n\n"
            f"Respected Sir / Madam,\n\n"
            f"Greetings from the Academic & Career Development Initiative.\n\n"
            f"We are writing to introduce a certified student career enhancement and upskilling program "
            f"specifically tailored for undergraduate students ({c.programmes_offered}) affiliated with {c.university}.\n\n"
            f"Our initiative conducts structured, practical masterclasses in contemporary industry skills, "
            f"interview readiness, and career pathways. We would be honored to partner with {c.college_name} "
            f"to organize a complimentary on-campus seminar or interactive webinar for your pre-final and final-year students.\n\n"
            f"Students may also explore the curriculum and register their interest voluntarily through their dedicated portal link:\n"
            f"{reg_link}\n\n"
            f"We strictly uphold student data privacy under the Digital Personal Data Protection (DPDP) Act 2023. "
            f"Participation is entirely voluntary, and student contact details are processed strictly for educational counseling.\n\n"
            f"We welcome the opportunity to discuss an institutional Memorandum of Understanding (MoU) or schedule "
            f"a brief introductory call with your Placement Cell at your convenience.\n\n"
            f"Warm regards,\n\n"
            f"Academic Partnerships & Student Outreach Directorate\n"
            f"Bengaluru Higher Education Collaborative\n"
            f"Contact: outreach@educationinitiative.org.in | +91 80 2345 6789\n"
        )

        queue_items.append(OutreachQueueItem(
            outreach_id=outreach_id,
            university=c.university,
            college_name=c.college_name,
            official_email=c.general_email,
            tpo_contact_page=c.tpo_contact_page,
            source_url=c.source_url,
            outreach_status="DRAFT_REVIEWABLE_OPERATOR_APPROVAL_REQUIRED",
            draft_subject=subject,
            draft_message=body,
            registration_link=reg_link,
            created_at=utc_now_iso(),
            college_code=code,
            delivery_status="not_dispatched_approval_required",
            reply_status="pending_response",
            follow_up_date="",
            sent_at="",
            campaign_id=campaign_id,
            qr_code_link=qr_link,
            registered_leads_count=0,
            verified_leads_count=0
        ))

    # Export to CSV
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow([
            "outreach_id", "university", "college_name", "official_email",
            "tpo_contact_page", "source_url", "outreach_status", "draft_subject",
            "draft_message", "registration_link", "created_at",
            "college_code", "delivery_status", "reply_status", "follow_up_date",
            "sent_at", "campaign_id", "qr_code_link", "registered_leads_count", "verified_leads_count"
        ])
        for item in queue_items:
            writer.writerow([
                item.outreach_id, item.university, item.college_name, item.official_email,
                item.tpo_contact_page, item.source_url, item.outreach_status, item.draft_subject,
                item.draft_message, item.registration_link, item.created_at,
                item.college_code, item.delivery_status, item.reply_status, item.follow_up_date,
                item.sent_at, item.campaign_id, item.qr_code_link, item.registered_leads_count, item.verified_leads_count
            ])

    return queue_items


def preview_college_outreach(college_code_or_name: str, queue_path: Path) -> Optional[Dict[str, Any]]:
    """Retrieve and format a specific college outreach draft for operator preview."""
    if not queue_path.exists():
        return None

    clean_query = college_code_or_name.strip().lower()
    with open(queue_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if (row.get("college_code", "").strip().lower() == clean_query or
                clean_query in row.get("college_name", "").strip().lower() or
                row.get("outreach_id", "").strip().lower() == clean_query):
                return {
                    "outreach_id": row.get("outreach_id"),
                    "university": row.get("university"),
                    "college_code": row.get("college_code"),
                    "college_name": row.get("college_name"),
                    "official_email": row.get("official_email"),
                    "outreach_status": row.get("outreach_status"),
                    "delivery_status": row.get("delivery_status"),
                    "subject": row.get("draft_subject"),
                    "message": row.get("draft_message"),
                    "registration_link": row.get("registration_link"),
                    "qr_code_link": row.get("qr_code_link"),
                    "registered_leads": row.get("registered_leads_count", "0"),
                    "verified_leads": row.get("verified_leads_count", "0")
                }
    return None


def dispatch_college_outreach(
    outreach_id: str,
    queue_path: Path,
    approve: bool = False
) -> Dict[str, Any]:
    """Execute review-before-send delivery of a single college outreach draft.

    Defaults strictly to review-before-send. Automated mass emailing is prohibited.
    """
    if not approve:
        return {
            "status": "approval_required",
            "message": "Dispatch blocked: Operator review and explicit approval (approve=True) required.",
            "outreach_id": outreach_id
        }

    smtp_host = os.environ.get("SMTP_HOST", "").strip()
    smtp_user = os.environ.get("SMTP_USER", "").strip()
    smtp_pass = os.environ.get("SMTP_PASS", "").strip()

    if not (smtp_host and smtp_user and smtp_pass):
        return {
            "status": "unconfigured_smtp",
            "message": "Dispatch approved but SMTP credentials are not configured in environment. No emails sent.",
            "outreach_id": outreach_id
        }

    # Find the outreach item
    if not queue_path.exists():
        return {"status": "error", "message": f"Queue file {queue_path} does not exist."}

    rows = []
    target_row = None
    with open(queue_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []
        for r in reader:
            if r.get("outreach_id") == outreach_id:
                target_row = r
            rows.append(r)

    if not target_row:
        return {"status": "not_found", "message": f"Outreach ID {outreach_id} not found."}

    # Send email
    to_email = target_row.get("official_email", "").strip()
    subject = target_row.get("draft_subject", "")
    message = target_row.get("draft_message", "")

    try:
        from email.message import EmailMessage
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = os.environ.get("SMTP_FROM_EMAIL", smtp_user)
        msg["To"] = to_email
        msg.set_content(message)

        port = int(os.environ.get("SMTP_PORT", "587"))
        with smtplib.SMTP(smtp_host, port, timeout=10) as server:
            if os.environ.get("SMTP_USE_TLS", "true").lower() == "true":
                server.starttls()
            server.login(smtp_user, smtp_pass)
            server.send_message(msg)

        target_row["delivery_status"] = "sent"
        target_row["sent_at"] = utc_now_iso()
        target_row["outreach_status"] = "DISPATCHED"

        # Update file
        with open(queue_path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

        return {"status": "success", "message": f"Email successfully dispatched to {to_email}", "outreach_id": outreach_id}

    except Exception as e:
        target_row["delivery_status"] = "failed"
        return {"status": "failed", "message": f"SMTP dispatch failed: {e}", "outreach_id": outreach_id}


def update_outreach_queue_metrics(queue_path: Path, db_path: Path) -> int:
    """Aggregate lead and verified counts from leads database and update outreach queue."""
    if not queue_path.exists() or not db_path.exists():
        return 0

    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        # Count total and verified leads by college
        lead_stats = {}
        rows = cur.execute("""
            SELECT college_name,
                   count(*) as total_leads,
                   sum(case when email_verification_status LIKE '%verified%' OR phone_verification_status LIKE '%verified%' then 1 else 0 end) as verified_leads
            FROM leads
            GROUP BY college_name
        """).fetchall()
        for r in rows:
            name_clean = str(r["college_name"] or "").strip().lower()
            lead_stats[name_clean] = {
                "total": int(r["total_leads"] or 0),
                "verified": int(r["verified_leads"] or 0)
            }
        conn.close()

        # Update queue CSV
        updated_rows = []
        with open(queue_path, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames or []
            for r in reader:
                col_name = str(r.get("college_name", "")).strip().lower()
                stats = lead_stats.get(col_name, {"total": 0, "verified": 0})
                r["registered_leads_count"] = str(stats["total"])
                r["verified_leads_count"] = str(stats["verified"])
                updated_rows.append(r)

        with open(queue_path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(updated_rows)

        return len(updated_rows)
    except Exception as e:
        logger.warning(f"Could not update outreach queue metrics: {e}")
        return 0

