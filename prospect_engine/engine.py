"""Fail-closed ingestion for authorised student/prospect exports.

No personal contact scraping occurs here. Sources must be authorised for
MBA marketing and client sharing, and every record must carry consent evidence.
"""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import json
import logging
from pathlib import Path
import re
import sys
from typing import Any, Iterable
import uuid

from .identity import identifier_keys, resolve_identity
from .normalization import (
    contact_fingerprint, email_looks_institutional,
    normalize_email, normalize_indian_mobile, normalize_year, truthy,
)

LOG = logging.getLogger("prospect_engine")

ALIASES = {
    "full_name": ("full_name", "name", "person_name", "student_name", "candidate_name"),
    "email": ("email", "email_id", "email_address", "personal_email", "student_email"),
    "mobile_number": ("mobile_number", "phone", "phone_number", "mobile", "personal_mobile"),
    "degree": ("degree", "course", "qualification", "education", "programme", "program"),
    "college_name": ("college_name", "college", "institution", "university_college"),
    "university": ("university", "university_name", "awarding_university", "affiliating_university"),
    "graduation_year": ("graduation_year", "passing_year", "year_of_completion", "completion_year", "batch_year"),
    "job_title": ("job_title", "title", "current_title", "designation", "headline", "position"),
    "company_name": ("company_name", "employer", "company", "organization", "organisation", "current_employer"),
    "employment_status": ("employment_status", "work_status", "current_employment_status"),
    "degree_level": ("degree_level", "qualification_level", "education_level"),
    "student_status": ("student_status", "enrollment_status", "enrolment_status", "study_status", "current_status"),
    "current_year_of_study": ("current_year_of_study", "year_of_study", "study_year", "current_semester"),
    "final_year_student": ("final_year_student", "is_final_year", "final_year", "final_year_status"),
    "academic_evidence_reference": ("academic_evidence_reference", "education_evidence_reference", "academic_source_url", "education_source_url"),
    "contact_type": ("contact_type", "contact_kind", "contact_role", "contact_label", "phone_type"),
    "marketing_consent": ("mba_marketing_consent", "marketing_consent", "consent_for_mba_marketing"),
    "email_consent": ("email_consent", "email_marketing_consent", "consent_email"),
    "phone_consent": ("phone_consent", "mobile_consent", "phone_marketing_consent", "whatsapp_consent"),
    "email_owner_verified": ("email_owner_verified", "email_ownership_verified"),
    "phone_owner_verified": ("phone_owner_verified", "phone_ownership_verified"),
    "provider_email_status": ("email_status", "email_verification_status", "email_quality"),
    "provider_phone_status": ("phone_status", "phone_verification_status", "mobile_status"),
    "source_record_id": ("source_record_id", "record_id", "lead_id", "id"),
    "source_updated_at": ("source_updated_at", "updated_at", "submitted_at", "created_at"),
    "consent_captured_at": ("consent_captured_at", "consent_timestamp", "submitted_at"),
    "consent_version": ("consent_version", "consent_text_version", "form_version"),
    "consent_evidence_reference": ("consent_evidence_reference", "consent_reference", "form_response_reference"),
}

OUTPUT_FIELDS = [
    "record_id", "full_name", "email", "mobile_number", "degree", "college_name",
    "university", "graduation_year", "degree_level", "student_status",
    "current_year_of_study", "final_year_student", "academic_evidence_reference",
    "job_title", "company_name", "employment_status", "record_type",
    "mba_marketing_consent", "email_consent", "phone_consent",
    "email_owner_verified", "phone_owner_verified",
    "provider_email_status", "provider_phone_status",
    "consent_captured_at", "consent_version", "consent_evidence_reference",
    "source_id", "source_record_id", "source_url", "source_updated_at",
    "source_permission_reference", "source_evidence_reference",
    "first_seen_at", "last_seen_at", "source_references", "quality_flags",
]
ROLE_CONTACT_TYPES = {
    "institution", "office", "college", "campus", "switchboard",
    "department", "admissions", "placement", "placements", "tpo", "admin",
    "reception", "front desk", "general enquiry", "general inquiries",
}
ROLE_CONTACT_PATTERN = re.compile(
    r"\b(?:institution|office|college|campus|switchboard|department|admissions?|"
    r"placement|placements|tpo|admin|reception|front desk|general enquiries?|"
    r"enquiry desk|help desk|registrar|principal|dean|student affairs)\b",
    re.IGNORECASE,
)
# Apply a narrower role pattern to job titles so ordinary roles such as Office Manager
# are not mistaken for a college switchboard/admissions mailbox.
INSTITUTION_ROLE_JOB_TITLE_PATTERN = re.compile(
    r"\b(?:placement|placements|admissions?|tpo|registrar|principal|dean|"
    r"campus director|student affairs|front desk|switchboard|reception)\b",
    re.IGNORECASE,
)
FINAL_YEAR_VALUES = {"final", "final year", "final-year", "last year", "last-year", "year 4", "4th year", "4th"}
ACTIVE_STUDENT_STATUSES = {
    "enrolled", "current student", "currently enrolled", "studying",
    "currently studying", "active enrolment", "active enrollment",
}
WORKING_STATUS_VALUES = {
    "employed", "working", "currently employed", "currently working",
    "self-employed", "freelancer", "working professional",
    "intern", "internship", "full-time", "part-time",
}



def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _column_key(value: Any) -> str:
    """Normalise column names across snake_case, camelCase, spaces and punctuation."""
    return "".join(char for char in str(value).casefold() if char.isalnum())


def pick(row: dict[str, Any], field: str) -> Any:
    values = {_column_key(key): value for key, value in row.items()}
    for alias in ALIASES.get(field, (field,)):
        value = values.get(_column_key(alias))
        if value is not None and str(value).strip() != "":
            return value

    # Some exports split a person's name into given/family name columns.
    if field == "full_name":
        first = values.get("firstname") or values.get("givenname") or ""
        last = values.get("lastname") or values.get("familyname") or ""
        combined = " ".join(str(part).strip() for part in (first, last) if str(part).strip())
        if combined:
            return combined
    return ""


def approved_source(source: dict[str, Any]) -> tuple[bool, list[str]]:
    reasons: list[str] = []
    if source.get("enabled") is not True:
        reasons.append("source_not_enabled_explicitly")
    if source.get("is_authorized") is not True:
        reasons.append("source_not_explicitly_authorized")
    purposes = source.get("allowed_purposes", [])
    if isinstance(purposes, str):
        purposes = [purposes]
    if "mba_marketing" not in {str(x).strip().lower() for x in purposes}:
        reasons.append("mba_marketing_not_in_allowed_purposes")
    if source.get("share_with_client") is not True:
        reasons.append("client_sharing_not_authorized")
    for key in ("permission_reference", "evidence_reference", "reviewed_by", "reviewed_at"):
        if not str(source.get(key) or "").strip():
            reasons.append(f"missing_{key}")
    return not reasons, reasons


def normalize_record(raw: dict[str, Any], source: dict[str, Any], now: str | None = None) -> dict[str, Any]:
    stamp = now or utc_now()
    name = " ".join(str(pick(raw, "full_name") or "").split())
    degree = " ".join(str(pick(raw, "degree") or "").split())
    college = " ".join(str(pick(raw, "college_name") or "").split())
    university = " ".join(str(pick(raw, "university") or "").split())
    year = normalize_year(pick(raw, "graduation_year"))

    marketing_consent = truthy(pick(raw, "marketing_consent"))
    email_consent = truthy(pick(raw, "email_consent"))
    phone_consent = truthy(pick(raw, "phone_consent"))
    email_owner_verified = truthy(pick(raw, "email_owner_verified"))
    phone_owner_verified = truthy(pick(raw, "phone_owner_verified"))
    role_type = " ".join(str(pick(raw, "contact_type") or "").strip().casefold().split())
    degree_level = " ".join(str(pick(raw, "degree_level") or "").strip().casefold().split())
    student_status = " ".join(str(pick(raw, "student_status") or "").strip().casefold().split())
    current_year_of_study = " ".join(str(pick(raw, "current_year_of_study") or "").strip().casefold().split())
    final_year_raw = " ".join(str(pick(raw, "final_year_student") or "").strip().casefold().split())
    final_year_value = (
        truthy(final_year_raw)
        or final_year_raw in FINAL_YEAR_VALUES
        or current_year_of_study in FINAL_YEAR_VALUES
    )
    academic_evidence_reference = str(pick(raw, "academic_evidence_reference") or "").strip()
    job_title = " ".join(str(pick(raw, "job_title") or "").split())
    company_name = " ".join(str(pick(raw, "company_name") or "").split())
    employment_status = " ".join(str(pick(raw, "employment_status") or "").strip().casefold().split())

    email = normalize_email(pick(raw, "email")) if marketing_consent and email_consent else ""
    mobile = normalize_indian_mobile(pick(raw, "mobile_number")) if marketing_consent and phone_consent else ""

    flags: list[str] = []
    if not name:
        flags.append("missing_name")
    if not degree or not college or not university or not year:
        flags.append("education_profile_incomplete")
    if not marketing_consent:
        flags.append("mba_marketing_consent_missing")
    if not email_consent:
        flags.append("email_consent_missing")
    if not phone_consent:
        flags.append("phone_consent_missing")
    if not pick(raw, "consent_captured_at"):
        flags.append("missing_consent_timestamp")
    if not pick(raw, "consent_version"):
        flags.append("missing_consent_version")
    if not pick(raw, "consent_evidence_reference"):
        flags.append("missing_record_consent_evidence")
    if pick(raw, "email") and email_consent and not email:
        flags.append("invalid_email")
    if email and email_looks_institutional(email):
        email = ""
        flags.append("institutional_or_role_email_rejected")
    if pick(raw, "mobile_number") and phone_consent and not mobile:
        flags.append("invalid_indian_mobile")
    if (
        role_type in ROLE_CONTACT_TYPES
        or ROLE_CONTACT_PATTERN.search(role_type)
        or INSTITUTION_ROLE_JOB_TITLE_PATTERN.search(job_title)
    ):
        email = ""
        mobile = ""
        flags.append("institutional_contact_role_rejected")

    consent_complete = all((
        marketing_consent, pick(raw, "consent_captured_at"),
        pick(raw, "consent_version"), pick(raw, "consent_evidence_reference"),
    ))
    if not consent_complete:
        email = ""
        mobile = ""
    if not email:
        email_owner_verified = False
    if not mobile:
        phone_owner_verified = False
    if email and not email_owner_verified:
        flags.append("email_owner_not_verified")
    if mobile and not phone_owner_verified:
        flags.append("phone_owner_not_verified")

    has_academic_profile = all((degree, college, university, year))
    is_current_student = student_status in ACTIVE_STUDENT_STATUSES
    is_current_professional = bool(job_title and company_name) and employment_status in WORKING_STATUS_VALUES
    if has_academic_profile and is_current_student:
        record_type = "student"
    elif is_current_professional:
        record_type = "professional"
    elif has_academic_profile:
        record_type = "student"
    elif job_title:
        record_type = "professional"
    else:
        record_type = "unknown"
    if record_type == "student" and not final_year_value:
        flags.append("final_year_status_unverified")
    if record_type == "student" and not academic_evidence_reference:
        flags.append("academic_evidence_reference_missing")
    if record_type == "professional" and not company_name:
        flags.append("employer_not_provided")
    source_id = str(source.get("source_id") or source.get("source_name") or "unknown_source")
    source_record_id = str(pick(raw, "source_record_id") or "").strip()
    primary = email or mobile
    if primary:
        record_key = contact_fingerprint("email" if email else "phone", primary)
    elif source_record_id:
        record_key = source_record_id
    else:
        record_key = uuid.uuid4().hex

    return {
        "record_id": f"{source_id}:{record_key[:24]}",
        "full_name": name,
        "email": email,
        "mobile_number": mobile,
        "degree": degree,
        "college_name": college,
        "university": university,
        "graduation_year": year,
        "degree_level": degree_level,
        "student_status": student_status,
        "current_year_of_study": current_year_of_study,
        "final_year_student": final_year_value,
        "academic_evidence_reference": academic_evidence_reference,
        "job_title": job_title,
        "company_name": company_name,
        "employment_status": employment_status,
        "record_type": record_type,
        "mba_marketing_consent": marketing_consent,
        "email_consent": email_consent and bool(email),
        "phone_consent": phone_consent and bool(mobile),
        "email_owner_verified": email_owner_verified and bool(email),
        "phone_owner_verified": phone_owner_verified and bool(mobile),
        "provider_email_status": str(pick(raw, "provider_email_status") or "").strip(),
        "provider_phone_status": str(pick(raw, "provider_phone_status") or "").strip(),
        "consent_captured_at": str(pick(raw, "consent_captured_at") or "").strip(),
        "consent_version": str(pick(raw, "consent_version") or "").strip(),
        "consent_evidence_reference": str(pick(raw, "consent_evidence_reference") or "").strip(),
        "source_id": source_id,
        "source_record_id": source_record_id,
        "source_url": str(source.get("source_url") or source.get("url") or "").strip(),
        "source_updated_at": str(pick(raw, "source_updated_at") or "").strip(),
        "source_permission_reference": str(source.get("permission_reference") or ""),
        "source_evidence_reference": str(source.get("evidence_reference") or ""),
        "first_seen_at": stamp,
        "last_seen_at": stamp,
        "source_references": str(source.get("source_url") or source.get("url") or source_id),
        "quality_flags": ";".join(flags),
    }


def read_csv(path: Path) -> Iterable[dict[str, Any]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        yield from csv.DictReader(handle)


def read_jsonl(path: Path) -> Iterable[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, 1):
            if not line.strip():
                continue
            item = json.loads(line)
            if not isinstance(item, dict):
                raise ValueError(f"{path}:{line_no}: each JSONL line must be an object")
            yield item


def load_registry(path: Path) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    sources = payload.get("sources", [])
    if not isinstance(sources, list):
        raise ValueError("source registry must contain a 'sources' array")
    return sources


def write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str] = OUTPUT_FIELDS) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def load_suppression_rows(path: Path) -> list[dict[str, Any]]:
    return list(read_csv(path)) if path.exists() else []


def suppression_keys(rows: list[dict[str, Any]]) -> set[tuple[str, str]]:
    return {
        (str(row.get("channel") or ""), str(row.get("fingerprint") or ""))
        for row in rows if row.get("channel") and row.get("fingerprint")
    }


def add_suppression(output_dir: Path, channel: str, value: str, reason: str) -> None:
    channel = channel.strip().lower()
    fingerprint = contact_fingerprint(channel, value)
    if not fingerprint:
        raise ValueError("The supplied contact value is not a valid email/mobile number")
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / "suppression.csv"
    rows = load_suppression_rows(path)
    if any(row.get("channel") == channel and row.get("fingerprint") == fingerprint for row in rows):
        return
    rows.append({
        "channel": channel, "fingerprint": fingerprint,
        "reason": reason.strip() or "user_requested_suppression",
        "created_at": utc_now(),
    })
    write_csv(path, rows, ["channel", "fingerprint", "reason", "created_at"])


def _append_flag(row: dict[str, Any], flag: str) -> None:
    flags = [x for x in str(row.get("quality_flags") or "").split(";") if x]
    if flag not in flags:
        flags.append(flag)
    row["quality_flags"] = ";".join(flags)


def _scrub_shared_existing_identifiers(
    records: list[dict[str, Any]],
    suppressed: set[tuple[str, str]],
    suppression_rows: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    owners: dict[tuple[str, str], set[str]] = {}
    for row in records:
        for channel, field in (("email", "email"), ("phone", "mobile_number")):
            value = row.get(field)
            fingerprint = contact_fingerprint(channel, value) if value else ""
            if fingerprint:
                owners.setdefault((channel, fingerprint), set()).add(str(row.get("record_id") or ""))
    shared = {key for key, ids in owners.items() if len(ids - {""}) > 1}
    for channel, fingerprint in shared:
        if (channel, fingerprint) not in suppressed:
            suppression_rows.append({
                "channel": channel, "fingerprint": fingerprint,
                "reason": "shared_identifier_found_in_existing_master",
                "created_at": utc_now(),
            })
            suppressed.add((channel, fingerprint))
    for row in records:
        for channel, field, consent_field, verified_field in (
            ("email", "email", "email_consent", "email_owner_verified"),
            ("phone", "mobile_number", "phone_consent", "phone_owner_verified"),
        ):
            value = row.get(field)
            fingerprint = contact_fingerprint(channel, value) if value else ""
            if fingerprint and (channel, fingerprint) in shared:
                row[field] = ""
                row[consent_field] = False
                row[verified_field] = False
                _append_flag(row, f"shared_{channel}_identifier_suppressed")
                _append_flag(row, "identity_review_required")
    return records


def _merge_record(existing: dict[str, Any], incoming: dict[str, Any]) -> dict[str, Any]:
    merged = dict(existing)
    for field in (
        "degree", "college_name", "university", "graduation_year", "degree_level",
        "student_status", "current_year_of_study", "final_year_student",
        "academic_evidence_reference", "job_title", "company_name", "employment_status",
    ):
        if not str(merged.get(field) or "").strip() and str(incoming.get(field) or "").strip():
            merged[field] = incoming[field]
    for field in ("email", "mobile_number"):
        if not str(merged.get(field) or "").strip() and str(incoming.get(field) or "").strip():
            merged[field] = incoming[field]
    for field in (
        "email_consent", "phone_consent", "email_owner_verified", "phone_owner_verified",
        "provider_email_status", "provider_phone_status", "consent_captured_at",
        "consent_version", "consent_evidence_reference",
    ):
        if str(incoming.get(field) or "").strip():
            merged[field] = incoming[field]
    refs = [x for x in str(merged.get("source_references", "")).split(" | ") if x]
    new_ref = str(incoming.get("source_references") or "")
    if new_ref and new_ref not in refs:
        refs.append(new_ref)
    merged["source_references"] = " | ".join(refs)
    merged["last_seen_at"] = incoming.get("last_seen_at") or utc_now()
    return merged


def _record_keys(row: dict[str, Any]) -> set[tuple[str, str]]:
    keys: set[tuple[str, str]] = set()
    if row.get("email"):
        keys.add(("email", contact_fingerprint("email", row["email"])))
    if row.get("mobile_number"):
        keys.add(("phone", contact_fingerprint("phone", row["mobile_number"])))
    return keys


def run_pipeline(registry_path: Path, base_dir: Path, output_dir: Path) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    sources = load_registry(registry_path)
    master_path = output_dir / "master_records.csv"
    existing = list(read_csv(master_path)) if master_path.exists() else []
    suppression_path = output_dir / "suppression.csv"
    suppression_rows = load_suppression_rows(suppression_path)
    suppressed = suppression_keys(suppression_rows)

    existing = _scrub_shared_existing_identifiers(existing, suppressed, suppression_rows)
    new_records: list[dict[str, Any]] = []
    updated_records: list[dict[str, Any]] = []
    duplicates: list[dict[str, Any]] = []
    conflicts: list[dict[str, Any]] = []
    quarantine: list[dict[str, Any]] = []
    source_report: list[dict[str, Any]] = []
    total_scanned = 0

    for source in sources:
        source_id = str(source.get("source_id") or "unnamed_source")
        source_type = str(source.get("type") or "csv").lower()
        if source.get("enabled") is not True:
            source_report.append({"source_id": source_id, "status": "disabled", "records_scanned": 0})
            continue
        allowed, reasons = approved_source(source)
        if not allowed:
            source_report.append({
                "source_id": source_id, "status": "blocked",
                "records_scanned": 0, "reason": ";".join(reasons),
            })
            continue

        try:
            if source_type == "linkedin_lead_sync":
                from .linkedin_lead_sync import fetch_linkedin_source
                iterator = iter(fetch_linkedin_source(source))
            elif source_type == "apify_dataset":
                from .apify_dataset import fetch_apify_dataset
                iterator = iter(fetch_apify_dataset(source))
            elif source_type in {"csv", "jsonl"}:
                source_path = (base_dir / str(source.get("path", ""))).resolve()
                if not source_path.is_relative_to(base_dir.resolve()):
                    raise ValueError("source path escapes project directory")
                if not source_path.exists() or not source_path.is_file():
                    raise FileNotFoundError(str(source_path))
                iterator = read_csv(source_path) if source_type == "csv" else read_jsonl(source_path)
            else:
                source_report.append({"source_id": source_id, "status": "unsupported_source_type", "records_scanned": 0})
                continue

            scanned = added = updated = duplicate_count = conflict_count = quarantined = 0
            for raw in iterator:
                total_scanned += 1
                scanned += 1
                row = normalize_record(raw, source)

                if not row["full_name"] or not (row["email"] or row["mobile_number"]):
                    _append_flag(row, "missing_name_or_consented_contact")
                    row["email"] = ""
                    row["mobile_number"] = ""
                    quarantine.append(row)
                    quarantined += 1
                    continue

                if not row["mba_marketing_consent"]:
                    _append_flag(row, "record_level_mba_consent_missing")
                    row["email"] = ""
                    row["mobile_number"] = ""
                    quarantine.append(row)
                    quarantined += 1
                    continue

                if _record_keys(row) & suppressed:
                    _append_flag(row, "suppressed_contact")
                    row["email"] = ""
                    row["mobile_number"] = ""
                    quarantine.append(row)
                    quarantined += 1
                    continue

                decision = resolve_identity(row, existing + new_records)
                if decision.status == "conflict":
                    candidate_keys = identifier_keys(row)
                    for matched_record in existing + new_records:
                        if candidate_keys & identifier_keys(matched_record):
                            _append_flag(matched_record, "identity_review_required")
                    if decision.reason == "same_contact_identifier_but_different_person_name":
                        target = next((r for r in existing + new_records if r.get("record_id") == decision.matched_record_id), None)
                        if target:
                            for key in decision.match_keys:
                                if key.startswith("email:") and target.get("email"):
                                    fingerprint = contact_fingerprint("email", target["email"])
                                    suppressed.add(("email", fingerprint))
                                    suppression_rows.append({
                                        "channel": "email", "fingerprint": fingerprint,
                                        "reason": "shared_email_identifier_conflict",
                                        "created_at": utc_now(),
                                    })
                                    target["email"] = ""
                                    target["email_consent"] = False
                                    target["email_owner_verified"] = False
                                    _append_flag(target, "shared_email_identifier_suppressed")
                                elif key.startswith("phone:") and target.get("mobile_number"):
                                    fingerprint = contact_fingerprint("phone", target["mobile_number"])
                                    suppressed.add(("phone", fingerprint))
                                    suppression_rows.append({
                                        "channel": "phone", "fingerprint": fingerprint,
                                        "reason": "shared_phone_identifier_conflict",
                                        "created_at": utc_now(),
                                    })
                                    target["mobile_number"] = ""
                                    target["phone_consent"] = False
                                    target["phone_owner_verified"] = False
                                    _append_flag(target, "shared_phone_identifier_suppressed")
                                if key.startswith(("email:", "phone:")):
                                    updated_records.append(dict(target))
                    _append_flag(row, decision.reason)
                    _append_flag(row, "identity_review_required")
                    row["email"] = ""
                    row["mobile_number"] = ""
                    conflicts.append(row)
                    conflict_count += 1
                    continue

                if decision.status == "review":
                    _append_flag(row, decision.reason)
                    row["email"] = ""
                    row["mobile_number"] = ""
                    conflicts.append(row)
                    conflict_count += 1
                    continue

                if decision.status == "duplicate":
                    target = next(r for r in existing + new_records if r.get("record_id") == decision.matched_record_id)
                    merged = _merge_record(target, row)
                    target.clear()
                    target.update(merged)
                    duplicates.append({
                        "incoming_record_id": row["record_id"],
                        "existing_record_id": decision.matched_record_id,
                        "source_id": source_id,
                        "reason": decision.reason,
                        "match_keys": ";".join(decision.match_keys),
                    })
                    updated_records.append(dict(merged))
                    updated += 1
                    duplicate_count += 1
                    continue

                new_records.append(row)
                added += 1

            source_report.append({
                "source_id": source_id, "status": "processed", "records_scanned": scanned,
                "new_records": added, "updated_existing": updated,
                "duplicates": duplicate_count, "conflicts": conflict_count,
                "quarantined": quarantined,
            })
        except Exception as exc:
            LOG.exception("Source failed: %s", source_id)
            source_report.append({
                "source_id": source_id, "status": "source_error",
                "records_scanned": 0, "reason": str(exc),
            })

    master = existing + new_records
    eligible = [
        r for r in master
        if truthy(r.get("mba_marketing_consent"))
        and (r.get("email") or r.get("mobile_number"))
        and "identity_review_required" not in str(r.get("quality_flags") or "").split(";")
    ]
    students = [r for r in eligible if r.get("record_type") == "student"]
    complete_contacts = [r for r in eligible if r.get("email") and r.get("mobile_number")]
    fully_verified = [
        r for r in complete_contacts
        if truthy(r.get("email_owner_verified")) and truthy(r.get("phone_owner_verified"))
        and truthy(r.get("email_consent")) and truthy(r.get("phone_consent"))
    ]
    # Client handoff requires both personal channels to be consented and owner-verified.
    # Student/professional cohorts remain separate, and "final year" is never inferred
    # solely from a graduation year.
    final_year_students = [
        r for r in fully_verified
        if r.get("record_type") == "student"
        and truthy(r.get("final_year_student"))
        and bool(re.search(
            r"\b(?:bachelor'?s?|undergraduate|under-graduate|ug)\b",
            r.get("degree_level", ""),
            re.IGNORECASE,
        ))
        and bool(r.get("academic_evidence_reference"))
        and r.get("student_status", "") in ACTIVE_STUDENT_STATUSES
    ]
    working_professionals = [
        r for r in fully_verified
        if r.get("record_type") == "professional"
        and bool(r.get("job_title"))
        and bool(r.get("company_name"))
        and r.get("employment_status", "") in WORKING_STATUS_VALUES
    ]
    client_ready = final_year_students + working_professionals
    client_fields = [
        "name", "email", "mobile_number", "lead_type", "degree", "degree_level",
        "college_name", "university", "graduation_year", "current_year_of_study",
        "job_title", "company_name", "source_id", "source_url",
        "academic_evidence_reference", "consent_version",
    ]
    client_rows = []
    for record in client_ready:
        client_rows.append({
            "name": record.get("full_name", ""),
            "email": record.get("email", ""),
            "mobile_number": record.get("mobile_number", ""),
            "lead_type": "final_year_bachelors_student" if record in final_year_students else "working_professional",
            "degree": record.get("degree", ""),
            "degree_level": record.get("degree_level", ""),
            "college_name": record.get("college_name", ""),
            "university": record.get("university", ""),
            "graduation_year": record.get("graduation_year", ""),
            "current_year_of_study": record.get("current_year_of_study", ""),
            "job_title": record.get("job_title", ""),
            "company_name": record.get("company_name", ""),
            "source_id": record.get("source_id", ""),
            "source_url": record.get("source_url", ""),
            "academic_evidence_reference": record.get("academic_evidence_reference", ""),
            "consent_version": record.get("consent_version", ""),
        })

    write_csv(master_path, master)
    write_csv(output_dir / "new_records.csv", new_records)
    write_csv(output_dir / "updated_records.csv", updated_records)
    write_csv(output_dir / "student_candidates.csv", students)
    write_csv(output_dir / "mba_marketing_candidates.csv", eligible)
    write_csv(output_dir / "complete_contact_candidates.csv", complete_contacts)
    write_csv(output_dir / "fully_verified_candidates.csv", fully_verified)
    write_csv(output_dir / "client_ready_leads.csv", client_rows, client_fields)
    write_csv(output_dir / "client_ready_student_leads.csv", [
        row for row in client_rows if row["lead_type"] == "final_year_bachelors_student"
    ], client_fields)
    write_csv(output_dir / "client_ready_professional_leads.csv", [
        row for row in client_rows if row["lead_type"] == "working_professional"
    ], client_fields)
    write_csv(output_dir / "duplicates.csv", duplicates, [
        "incoming_record_id", "existing_record_id", "source_id", "reason", "match_keys",
    ])
    write_csv(output_dir / "identity_conflicts.csv", conflicts)
    write_csv(output_dir / "quarantine.csv", quarantine)
    write_csv(suppression_path, suppression_rows, ["channel", "fingerprint", "reason", "created_at"])

    report = {
        "generated_at": utc_now(),
        "records_scanned_this_run": total_scanned,
        "existing_master_records_before_run": len(existing),
        "new_unique_records_this_run": len(new_records),
        "updated_existing_records_this_run": len(updated_records),
        "master_records_total": len(master),
        "student_candidates_total": len(students),
        "mba_marketing_candidates_total": len(eligible),
        "complete_email_and_phone_total": len(complete_contacts),
        "fully_owner_verified_email_and_phone_total": len(fully_verified),
        "client_ready_leads_total": len(client_rows),
        "client_ready_final_year_bachelors_students_total": len(final_year_students),
        "client_ready_working_professionals_total": len(working_professionals),
        "duplicates_detected_this_run": len(duplicates),
        "identity_conflicts_this_run": len(conflicts),
        "quarantined_this_run": len(quarantine),
        "suppression_entries_total": len(suppression_rows),
        "source_results": source_report,
        "contact_verification_note": "Formatting and provider status are not proof of contact ownership.",
        "student_classification_note": "Final-year bachelor status additionally requires an explicit final-year marker, active enrolment status, bachelor degree level and academic evidence reference.",
        "client_delivery_note": "client_ready_leads.csv contains only dual-channel consented and owner-verified personal contacts; institution role contacts and unverified numbers are excluded.",
    }
    (output_dir / "run_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Import authorised prospect datasets with strict identity resolution.")
    parser.add_argument("--registry", default="config/source_registry.json")
    parser.add_argument("--base-dir", default=".")
    parser.add_argument("--output-dir", default="output/prospect_engine")
    parser.add_argument("--suppress-email", default="")
    parser.add_argument("--suppress-phone", default="")
    parser.add_argument("--suppression-reason", default="user_requested_suppression")
    args = parser.parse_args(argv)

    base = Path(args.base_dir).resolve()
    output = (base / args.output_dir).resolve()
    if args.suppress_email or args.suppress_phone:
        if args.suppress_email:
            add_suppression(output, "email", args.suppress_email, args.suppression_reason)
        if args.suppress_phone:
            add_suppression(output, "phone", args.suppress_phone, args.suppression_reason)
        print("Suppression fingerprint stored; raw contact value was not written.")
        return 0

    registry = (base / args.registry).resolve()
    if not registry.exists():
        LOG.error("Source registry not found: %s; copy config/source_registry.example.json first", registry)
        return 2
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        report = run_pipeline(registry, base, output)
    except Exception:
        LOG.exception("Prospect pipeline failed")
        return 1
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
