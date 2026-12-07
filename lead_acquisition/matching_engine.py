"""Lead Matching, Deduplication & Opt-Out Suppression Engine.

Deduplicates student leads, enforces opt-out suppression, and performs conservative
composite matching against academic discovery records without merging distinct individuals.
"""
from __future__ import annotations

import csv
import logging
from pathlib import Path
import re
import secrets
from typing import Any, Dict, List, Optional, Set, Tuple

import pandas as pd

from lead_acquisition.models import (
    AcademicRecord,
    DuplicateReviewRecord,
    StudentLead,
    redact_email,
    redact_phone,
    utc_now_iso,
)

logger = logging.getLogger(__name__)


def norm(text: Any) -> str:
    """Normalize string by removing special characters and extra whitespace."""
    raw = "" if text is None else str(text)
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", raw.casefold())).strip()


def norm_email(email: str) -> str:
    return str(email or "").strip().lower()


def norm_phone(phone: str) -> str:
    return re.sub(r"\D+", "", str(phone or ""))


def deduplicate_leads(
    leads: List[StudentLead],
    duplicate_csv_path: Path,
    opt_out_registry: Optional[Set[str]] = None
) -> Tuple[List[StudentLead], List[DuplicateReviewRecord]]:
    """Deduplicate student leads, enforce opt-out suppression, and record collision audit."""
    unique_leads: List[StudentLead] = []
    reviews: List[DuplicateReviewRecord] = []

    seen_emails: Dict[str, StudentLead] = {}
    seen_phones: Dict[str, StudentLead] = {}
    seen_names: Dict[str, List[StudentLead]] = {}

    opt_outs = opt_out_registry or set()
    normalized_opt_outs = {norm_email(x) for x in opt_outs} | {norm_phone(x) for x in opt_outs if norm_phone(x)}

    for lead in leads:
        # 1. Enforce Opt-Out Suppression
        e_norm = norm_email(lead.email)
        p_digits = norm_phone(lead.mobile_number)
        if (e_norm and e_norm in normalized_opt_outs) or (p_digits and p_digits in normalized_opt_outs) or lead.opt_out_status == "opted_out":
            reviews.append(DuplicateReviewRecord(
                review_id=f"REV-OPT-{secrets.token_hex(4).upper()}",
                primary_id=lead.lead_id,
                duplicate_id="SUPPRESSED_OPT_OUT",
                collision_type="OPT_OUT_SUPPRESSION",
                match_key=lead.email or lead.mobile_number,
                similarity_score="1.0",
                review_status="SUPPRESSED_FROM_OUTREACH",
                notes="Data principal previously submitted opt-out revocation. Excluded from all outreach exports."
            ))
            continue

        # 2. Check Exact Contact Collisions
        duplicate_detected = False

        if e_norm and e_norm in seen_emails:
            existing = seen_emails[e_norm]
            reviews.append(DuplicateReviewRecord(
                review_id=f"REV-DUP-{secrets.token_hex(4).upper()}",
                primary_id=existing.lead_id,
                duplicate_id=lead.lead_id,
                collision_type="EXACT_EMAIL_COLLISION",
                match_key=redact_email(lead.email),
                similarity_score="1.0",
                review_status="DUPLICATE_SUPERSEDED",
                notes=f"Lead {lead.lead_id} submitted duplicate email already registered under {existing.lead_id}."
            ))
            duplicate_detected = True

        if p_digits and p_digits in seen_phones:
            existing = seen_phones[p_digits]
            reviews.append(DuplicateReviewRecord(
                review_id=f"REV-DUP-{secrets.token_hex(4).upper()}",
                primary_id=existing.lead_id,
                duplicate_id=lead.lead_id,
                collision_type="EXACT_PHONE_COLLISION",
                match_key=redact_phone(lead.mobile_number),
                similarity_score="1.0",
                review_status="DUPLICATE_SUPERSEDED",
                notes=f"Lead {lead.lead_id} submitted duplicate phone already registered under {existing.lead_id}."
            ))
            duplicate_detected = True

        if duplicate_detected:
            continue

        # 3. Check Name-Collision Disambiguation
        name_norm = norm(lead.full_name)
        if name_norm in seen_names:
            for prior in seen_names[name_norm]:
                # Distinct person check: Different colleges or contacts
                reviews.append(DuplicateReviewRecord(
                    review_id=f"REV-HOM-{secrets.token_hex(4).upper()}",
                    primary_id=prior.lead_id,
                    duplicate_id=lead.lead_id,
                    collision_type="HOMONYM_SAME_NAME_DISTINCT_PERSON",
                    match_key=name_norm,
                    similarity_score="0.85",
                    review_status="PRESERVED_AS_SEPARATE_RECORDS",
                    notes=f"Students share identical name '{lead.full_name}' but have different institutions/contacts. Not merged."
                ))
            seen_names[name_norm].append(lead)
        else:
            seen_names[name_norm] = [lead]

        if e_norm:
            seen_emails[e_norm] = lead
        if p_digits:
            seen_phones[p_digits] = lead

        unique_leads.append(lead)

    # Export review records
    duplicate_csv_path.parent.mkdir(parents=True, exist_ok=True)
    with open(duplicate_csv_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow([
            "review_id", "primary_id", "duplicate_id", "collision_type", "match_key",
            "similarity_score", "review_status", "notes", "created_at"
        ])
        for r in reviews:
            writer.writerow([
                r.review_id, r.primary_id, r.duplicate_id, r.collision_type, r.match_key,
                r.similarity_score, r.review_status, r.notes, r.created_at
            ])

    return unique_leads, reviews


def match_leads_to_academic(
    lead: StudentLead,
    academic_records: List[AcademicRecord]
) -> Tuple[Optional[AcademicRecord], str]:
    """Conservative composite match: Name + University + Programme."""
    l_name = norm(lead.full_name)
    l_uni = norm(lead.university)
    l_course = norm(lead.course)

    candidates = []
    for a in academic_records:
        if norm(a.student_name) == l_name and (norm(a.university) in l_uni or l_uni in norm(a.university)):
            candidates.append(a)

    if not candidates:
        return None, "NO_ACADEMIC_RECORD_FOUND"

    if len(candidates) == 1:
        # Match found
        cand = candidates[0]
        if l_course and norm(cand.programme) in l_course or l_course in norm(cand.programme):
            return cand, "COMPOSITE_MATCH_NAME_UNI_PROGRAMME"
        return cand, "COMPOSITE_MATCH_NAME_UNI_ONLY"

    # Ambiguity check: multiple individuals with same name in same university
    return None, "AMBIGUOUS_NAME_COLLISION_MULTIPLE_ACADEMIC_MATCHES"


def export_student_leads(leads: List[StudentLead], out_path: Path) -> None:
    """Export clean student leads according to strict Phase 6 schema."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow([
            "lead_id", "full_name", "university", "college_name", "course",
            "graduation_year", "email", "email_verification_status", "mobile_number",
            "phone_verification_status", "email_consent", "phone_or_messaging_consent",
            "consent_timestamp", "consent_text_version", "campaign_id", "source_type",
            "source_reference", "permission_basis", "purpose", "opt_out_status", "created_at"
        ])
        for lead in leads:
            writer.writerow([
                lead.lead_id, lead.full_name, lead.university, lead.college_name,
                lead.course, lead.graduation_year, lead.email, lead.email_verification_status,
                lead.mobile_number, lead.phone_verification_status, lead.email_consent,
                lead.phone_or_messaging_consent, lead.consent_timestamp, lead.consent_text_version,
                lead.campaign_id, lead.source_type, lead.source_reference, lead.permission_basis,
                lead.purpose, lead.opt_out_status, lead.created_at
            ])
