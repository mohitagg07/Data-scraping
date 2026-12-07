"""Data models and schemas for the Automated Lead Acquisition Pipeline."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import re
from typing import Any, Optional


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO 8601 format."""
    return datetime.now(timezone.utc).isoformat()


def redact_phone(phone: str) -> str:
    """Redact personal mobile number for logging and audit displays."""
    clean = re.sub(r"\D+", "", str(phone or ""))
    if len(clean) >= 10:
        return f"{clean[:3]}*****{clean[-2:]}"
    elif len(clean) >= 4:
        return f"{clean[:2]}***{clean[-1:]}"
    return "****"


def redact_email(email: str) -> str:
    """Redact personal email address for logging and audit displays."""
    raw = str(email or "").strip().lower()
    if "@" not in raw:
        return "****"
    user, domain = raw.split("@", 1)
    if len(user) <= 2:
        redacted_user = user[:1] + "*"
    else:
        redacted_user = user[:2] + "*" * (len(user) - 2)
    return f"{redacted_user}@{domain}"


@dataclass
class OfficialSource:
    university: str
    college_name: str
    source_type: str
    source_url: str
    title: str
    publication_date: str
    retrieval_date: str
    http_status: str
    verification_status: str
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class CollegeProfile:
    university: str
    college_code: str
    college_name: str
    college_type: str
    address: str
    taluk: str
    district: str
    management_type: str
    aishe_code: str
    institutional_phone: str
    general_email: str
    official_website: str
    tpo_contact_page: str
    programmes_offered: str
    academic_year: str
    source_url: str
    source_type: str
    record_status: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class AcademicRecord:
    record_id: str
    student_name: str
    university: str
    college_name: str
    programme: str
    programme_level: str
    academic_year: str
    graduation_year: str
    status: str
    source_document_type: str
    source_url: str
    source_listing_url: str
    source_document_title: str
    pdf_page_number: str
    source_rank: str
    application_id: str
    academic_evidence: str
    identity_collision_status: str
    collected_at: str = field(default_factory=utc_now_iso)
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class StudentLead:
    lead_id: str
    full_name: str
    university: str
    college_name: str
    course: str
    graduation_year: str
    email: str
    email_verification_status: str
    mobile_number: str
    phone_verification_status: str
    email_consent: str
    phone_or_messaging_consent: str
    consent_timestamp: str
    consent_text_version: str
    campaign_id: str
    source_type: str
    source_reference: str
    permission_basis: str
    purpose: str
    opt_out_status: str = "active"
    created_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class OutreachQueueItem:
    outreach_id: str
    university: str
    college_name: str
    official_email: str
    tpo_contact_page: str
    source_url: str
    outreach_status: str
    draft_subject: str
    draft_message: str
    registration_link: str
    created_at: str = field(default_factory=utc_now_iso)
    college_code: str = ""
    delivery_status: str = "not_dispatched_approval_required"
    reply_status: str = "pending_response"
    follow_up_date: str = ""
    sent_at: str = ""
    campaign_id: str = "CAMP_COLLEGE_OUTREACH"
    qr_code_link: str = ""
    registered_leads_count: int = 0
    verified_leads_count: int = 0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ImportAuditRecord:
    import_id: str
    student_name: str
    university: str
    college_name: str
    programme: str
    email: str
    mobile_number: str
    contact_source: str
    source_reference: str
    permission_basis: str
    authorized_purpose: str
    consent_status: str
    date_received: str
    import_disposition: str
    rejection_reason: str
    created_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class VerificationLog:
    audit_id: str
    lead_id: str
    contact_type: str
    contact_value_redacted: str
    verification_check: str
    provider_used: str
    execution_mode: str
    result_status: str
    failure_reason: str
    timestamp: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class DuplicateReviewRecord:
    review_id: str
    primary_id: str
    duplicate_id: str
    collision_type: str
    match_key: str
    similarity_score: str
    review_status: str
    notes: str
    created_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
