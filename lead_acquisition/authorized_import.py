"""Authorized External Contact Import & Provenance Quarantine.

Imports external contact rosters from institutions or licensed providers, validating
mandatory DPDP consent metadata, authorized purpose, and permission references.
"""
from __future__ import annotations

import csv
import logging
from pathlib import Path
import re
import secrets
from typing import Any, Dict, List, Tuple

import pandas as pd

from lead_acquisition.models import ImportAuditRecord, StudentLead, utc_now_iso

logger = logging.getLogger(__name__)

ALLOWED_BASES = {"student_opt_in", "institution_authorized", "licensed_provider"}
ALLOWED_CONSENT_STATUSES = {"granted", "authorized", "licensed"}
PERMITTED_PURPOSES_REGEX = re.compile(r"marketing|career|education|outreach|student opportunity|course counseling|training|skill|masterclass|course", re.I)
RESTRICTED_PURPOSES_REGEX = re.compile(
    r"\b(?:not for|no|do not|don't|cannot|can't|prohibited|forbidden|disallowed|"
    r"restricted from|not authorised for|not authorized for|excluded from)\b",
    re.I
)


def import_authorized_contacts(
    input_csv_path: Path,
    audit_csv_path: Path
) -> Tuple[List[StudentLead], List[ImportAuditRecord]]:
    """Ingest external contacts, quarantine non-compliant rows, and return valid leads."""
    accepted_leads: List[StudentLead] = []
    audit_records: List[ImportAuditRecord] = []

    if not input_csv_path.exists():
        logger.info(f"External contact file {input_csv_path} does not exist. Zero records imported.")
        # Write empty audit file with headers
        write_audit_csv(audit_csv_path, audit_records)
        return accepted_leads, audit_records

    try:
        df = pd.read_csv(input_csv_path)
    except Exception as e:
        logger.error(f"Failed to read {input_csv_path}: {e}")
        write_audit_csv(audit_csv_path, audit_records)
        return accepted_leads, audit_records

    def get_str(col: str) -> str:
        val = row.get(col, "")
        if pd.isna(val):
            return ""
        s = str(val).strip()
        return "" if s.lower() == "nan" else s

    for idx, row in df.iterrows():
        import_id = f"IMP-{secrets.token_hex(4).upper()}"
        name = get_str("student_name") or get_str("full_name")
        uni = get_str("university")
        college = get_str("college_name") or get_str("college")
        prog = get_str("programme") or get_str("course")
        email = (get_str("email_id") or get_str("email")).lower()
        mobile = get_str("mobile_number") or get_str("mobile")
        source = get_str("contact_source")
        perm_ref = get_str("permission_reference") or get_str("source_reference")
        basis = get_str("permission_basis").lower()
        purpose = get_str("allowed_use") or get_str("purpose")
        consent = get_str("consent_status").lower()
        date_rec = get_str("date_received") or utc_now_iso()

        # Provenance validation rules
        rejection_reasons = []

        if not name:
            rejection_reasons.append("MISSING_STUDENT_NAME")
        if not email and not mobile:
            rejection_reasons.append("MISSING_BOTH_EMAIL_AND_MOBILE")
        vague_terms = ["scraped", "internet", "web", "public", "leak", "telegram", "whatsapp broker"]
        if not source or any(term in source.lower() for term in vague_terms):
            rejection_reasons.append("UNVERIFIED_OR_VAGUE_CONTACT_SOURCE")
        if basis not in ALLOWED_BASES:
            rejection_reasons.append(f"UNAUTHORIZED_PERMISSION_BASIS: '{basis}' not in {ALLOWED_BASES}")
        if consent not in ALLOWED_CONSENT_STATUSES:
            rejection_reasons.append(f"INVALID_CONSENT_STATUS: '{consent}' not in {ALLOWED_CONSENT_STATUSES}")
        if not perm_ref:
            rejection_reasons.append("MISSING_PERMISSION_DOCUMENT_REFERENCE")
        if not purpose or not PERMITTED_PURPOSES_REGEX.search(purpose):
            rejection_reasons.append("PURPOSE_DOES_NOT_PERMIT_EDUCATIONAL_OUTREACH")
        if RESTRICTED_PURPOSES_REGEX.search(purpose):
            rejection_reasons.append("PURPOSE_EXPLICITLY_RESTRICTS_PROMOTIONAL_COMMUNICATION")

        if rejection_reasons:
            audit_records.append(ImportAuditRecord(
                import_id=import_id,
                student_name=name,
                university=uni,
                college_name=college,
                programme=prog,
                email=email,
                mobile_number=mobile,
                contact_source=source,
                source_reference=perm_ref,
                permission_basis=basis,
                authorized_purpose=purpose,
                consent_status=consent,
                date_received=date_rec,
                import_disposition="QUARANTINED_REJECTED",
                rejection_reason="; ".join(rejection_reasons)
            ))
        else:
            audit_records.append(ImportAuditRecord(
                import_id=import_id,
                student_name=name,
                university=uni,
                college_name=college,
                programme=prog,
                email=email,
                mobile_number=mobile,
                contact_source=source,
                source_reference=perm_ref,
                permission_basis=basis,
                authorized_purpose=purpose,
                consent_status=consent,
                date_received=date_rec,
                import_disposition="ACCEPTED_AUTHORIZED",
                rejection_reason=""
            ))

            lead_id = f"LEAD-IMP-{secrets.token_hex(4).upper()}"
            accepted_leads.append(StudentLead(
                lead_id=lead_id,
                full_name=name,
                university=uni,
                college_name=college,
                course=prog,
                graduation_year=str(row.get("graduation_year", "2026")),
                email=email,
                email_verification_status="verified_external_authorized" if email else "none",
                mobile_number=mobile,
                phone_verification_status="verified_external_authorized" if mobile else "none",
                email_consent="granted",
                phone_or_messaging_consent="granted",
                consent_timestamp=date_rec,
                consent_text_version="EXTERNAL_AUTHORIZED_CONSENT_V1",
                campaign_id="AUTHORIZED_IMPORT",
                source_type="authorized_external_import",
                source_reference=f"{source}:{perm_ref}",
                permission_basis=basis,
                purpose=purpose,
                opt_out_status="active"
            ))

    write_audit_csv(audit_csv_path, audit_records)
    return accepted_leads, audit_records


def write_audit_csv(out_path: Path, audit_records: List[ImportAuditRecord]) -> None:
    """Write import audit trail CSV."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow([
            "import_id", "student_name", "university", "college_name", "programme",
            "email", "mobile_number", "contact_source", "source_reference",
            "permission_basis", "authorized_purpose", "consent_status", "date_received",
            "import_disposition", "rejection_reason", "created_at"
        ])
        for r in audit_records:
            writer.writerow([
                r.import_id, r.student_name, r.university, r.college_name, r.programme,
                r.email, r.mobile_number, r.contact_source, r.source_reference,
                r.permission_basis, r.authorized_purpose, r.consent_status, r.date_received,
                r.import_disposition, r.rejection_reason, r.created_at
            ])
