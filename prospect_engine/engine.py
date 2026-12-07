"""Permission-gated prospect ingestion, normalisation, deduplication and QA."""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import json
import logging
from pathlib import Path
import re
import sys
import uuid
from typing import Any, Iterable

LOG = logging.getLogger("prospect_engine")

ALIASES = {
    "full_name": ("full_name", "name", "person_name", "student_name", "candidate_name"),
    "email": ("email", "email_address", "work_email", "personal_email", "student_email"),
    "mobile_number": ("mobile_number", "phone", "phone_number", "mobile", "personal_mobile"),
    "degree": ("degree", "course", "qualification", "education", "programme", "program"),
    "college_name": ("college_name", "college", "institution", "school", "university_college"),
    "university": ("university", "university_name", "awarding_university", "affiliating_university"),
    "graduation_year": ("graduation_year", "passing_year", "year_of_completion", "completion_year", "batch_year"),
    "job_title": ("job_title", "title", "current_title", "designation", "headline"),
    "marketing_consent": ("mba_marketing_consent", "marketing_consent", "consent_for_mba_marketing"),
    "email_consent": ("email_consent", "email_marketing_consent", "consent_email"),
    "phone_consent": ("phone_consent", "mobile_consent", "phone_marketing_consent", "whatsapp_consent"),
    "email_owner_verified": ("email_owner_verified", "email_ownership_verified"),
    "phone_owner_verified": ("phone_owner_verified", "phone_ownership_verified"),
    "provider_email_status": ("email_status", "email_verification_status", "email_quality"),
    "provider_phone_status": ("phone_status", "phone_verification_status", "mobile_status"),
    "source_record_id": ("source_record_id", "record_id", "lead_id", "id"),
    "source_updated_at": ("source_updated_at", "updated_at", "submitted_at", "created_at"),
}

OUTPUT_FIELDS = [
    "record_id", "full_name", "email", "mobile_number", "degree", "college_name",
    "university", "graduation_year", "job_title", "record_type", "email_consent",
    "phone_consent", "email_owner_verified", "phone_owner_verified",
    "provider_email_status", "provider_phone_status", "source_id", "source_record_id",
    "source_updated_at", "first_seen_at", "last_seen_at", "mba_marketing_consent",
    "share_with_client", "permission_reference", "evidence_reference", "quality_flags"
]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def truthy(value: Any) -> bool:
    return str(value or "").strip().lower() in {"1", "true", "yes", "y", "accepted", "granted", "opted_in"}


def pick(row: dict[str, Any], field: str) -> Any:
    values = {str(k).strip().lower(): v for k, v in row.items()}
    for alias in ALIASES.get(field, (field,)):
        if alias in values and values[alias] not in (None, ""):
            return values[alias]
    return ""


def normalize_email(value: Any) -> tuple[str, str]:
    email = str(value or "").strip().lower()
    pattern = r"[A-Z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?(?:\.[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?)+"
    if not email:
        return "", "missing_email"
    if len(email) > 254 or not re.fullmatch(pattern, email, re.I):
        return "", "invalid_email_syntax"
    return email, "syntax_only_not_owner_verified"


def normalize_indian_mobile(value: Any) -> tuple[str, str]:
    raw = str(value or "").strip()
    if not raw:
        return "", "missing_mobile"
    digits = re.sub(r"\D", "", raw)
    if digits.startswith("0091") and len(digits) == 14:
        digits = digits[4:]
    elif digits.startswith("91") and len(digits) == 12:
        digits = digits[2:]
    elif digits.startswith("0") and len(digits) == 11:
        digits = digits[1:]
    if len(digits) != 10 or digits[0] not in "6789":
        return "", "invalid_indian_mobile_format"
    return digits, "format_only_not_owner_verified"


def normalize_year(value: Any) -> tuple[str, str]:
    raw = str(value or "").strip()
    match = re.fullmatch(r"(?:20)?(\d{2})\.0", raw)
    if match:
        raw = "20" + match.group(1)
    match = re.search(r"\b(20\d{2})\b", raw)
    if not match:
        return "", "missing_or_unparseable_graduation_year"
    year = int(match.group(1))
    if year < 2000 or year > datetime.now().year + 8:
        return "", "graduation_year_out_of_expected_range"
    return str(year), "ok"


def approved_source(source: dict[str, Any]) -> tuple[bool, list[str]]:
    reasons = []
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
    email, email_note = normalize_email(pick(raw, "email"))
    mobile, mobile_note = normalize_indian_mobile(pick(raw, "mobile_number"))
    year, year_note = normalize_year(pick(raw, "graduation_year"))
    degree = " ".join(str(pick(raw, "degree") or "").split())
    college = " ".join(str(pick(raw, "college_name") or "").split())
    university = " ".join(str(pick(raw, "university") or "").split())

    # Never infer student status from a job title or seniority label.
    record_type = "student" if all((degree, college, university, year)) else (
        "professional" if pick(raw, "job_title") else "unknown"
    )
    email_consent = truthy(pick(raw, "email_consent"))
    phone_consent = truthy(pick(raw, "phone_consent"))
    marketing_consent = truthy(pick(raw, "marketing_consent"))
    email_owner_verified = truthy(pick(raw, "email_owner_verified"))
    phone_owner_verified = truthy(pick(raw, "phone_owner_verified"))

    if not email_consent:
        email = ""
    if not phone_consent:
        mobile = ""

    flags = []
    for note in (email_note, mobile_note, year_note):
        if note not in {"ok", "syntax_only_not_owner_verified", "format_only_not_owner_verified"}:
            flags.append(note)
    if email and not email_owner_verified:
        flags.append("email_owner_not_verified")
    if mobile and not phone_owner_verified:
        flags.append("phone_owner_not_verified")
    if record_type != "student":
        flags.append("education_profile_incomplete_not_classified_as_student")
    if not marketing_consent:
        flags.append("mba_marketing_consent_missing")

    source_id = str(source.get("source_id") or source.get("source_name") or "unknown_source")
    source_record_id = str(pick(raw, "source_record_id") or "").strip()
    identity = email or mobile or source_record_id or uuid.uuid4().hex
    return {
        "record_id": f"{source_id}:{identity}",
        "full_name": name,
        "email": email,
        "mobile_number": mobile,
        "degree": degree,
        "college_name": college,
        "university": university,
        "graduation_year": year,
        "job_title": str(pick(raw, "job_title") or "").strip(),
        "record_type": record_type,
        "email_consent": email_consent,
        "phone_consent": phone_consent,
        "email_owner_verified": email_owner_verified,
        "phone_owner_verified": phone_owner_verified,
        "provider_email_status": str(pick(raw, "provider_email_status") or "").strip(),
        "provider_phone_status": str(pick(raw, "provider_phone_status") or "").strip(),
        "source_id": source_id,
        "source_record_id": source_record_id,
        "source_updated_at": str(pick(raw, "source_updated_at") or "").strip(),
        "first_seen_at": stamp,
        "last_seen_at": stamp,
        "mba_marketing_consent": marketing_consent,
        "share_with_client": source.get("share_with_client") is True,
        "permission_reference": str(source.get("permission_reference") or ""),
        "evidence_reference": str(source.get("evidence_reference") or ""),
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
                raise ValueError(f"{path}:{line_no}: every JSONL line must be an object")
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


def identity_keys(row: dict[str, Any]) -> set[str]:
    keys = set()
    if row.get("email"):
        keys.add("email:" + row["email"].strip().lower())
    if row.get("mobile_number"):
        keys.add("phone:" + row["mobile_number"].strip())
    return keys


def run_pipeline(registry_path: Path, base_dir: Path, output_dir: Path) -> dict[str, Any]:
    sources = load_registry(registry_path)
    master_path = output_dir / "master_records.csv"
    existing = list(read_csv(master_path)) if master_path.exists() else []
    seen = {}
    for row in existing:
        for key in identity_keys(row):
            seen.setdefault(key, row.get("record_id", "existing"))

    new_records, duplicates, quarantined, source_report = [], [], [], []
    student_this_run = marketing_this_run = verified_this_run = total_scanned = 0

    for source in sources:
        source_id = str(source.get("source_id") or "unnamed_source")
        source_type = str(source.get("type") or "csv").lower()
        if source.get("enabled") is not True:
            source_report.append({"source_id": source_id, "status": "disabled", "records_scanned": 0})
            continue
        allowed, reasons = approved_source(source)
        if not allowed:
            source_report.append({"source_id": source_id, "status": "blocked", "records_scanned": 0, "reason": ";".join(reasons)})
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

            scanned = added = duped = 0
            for raw in iterator:
                scanned += 1
                total_scanned += 1
                row = normalize_record(raw, source)
                if not row["full_name"] or not (row["email"] or row["mobile_number"]):
                    row["quality_flags"] += (";" if row["quality_flags"] else "") + "missing_name_or_consented_contact"
                    quarantined.append(row)
                    continue
                if not row["mba_marketing_consent"]:
                    row["quality_flags"] += (";" if row["quality_flags"] else "") + "record_level_mba_marketing_consent_missing"
                    quarantined.append(row)
                    continue
                keys = identity_keys(row)
                match = next(((key, seen[key]) for key in keys if key in seen), None)
                if match:
                    duplicates.append({"record_id": row["record_id"], "duplicate_of": match[1], "match_key": match[0], "source_id": source_id})
                    duped += 1
                    continue
                for key in keys:
                    seen[key] = row["record_id"]
                new_records.append(row)
                added += 1
                if row["record_type"] == "student":
                    student_this_run += 1
                marketing_this_run += 1
                if row["email_owner_verified"] and row["phone_owner_verified"] and row["email_consent"] and row["phone_consent"]:
                    verified_this_run += 1
            source_report.append({"source_id": source_id, "status": "processed", "records_scanned": scanned, "new_records": added, "duplicates": duped})
        except Exception as exc:
            LOG.exception("Source failed: %s", source_id)
            source_report.append({"source_id": source_id, "status": "source_error", "records_scanned": 0, "reason": str(exc)})

    master = existing + new_records
    students = [r for r in master if r.get("record_type") == "student"]
    marketing = [
        r for r in master
        if str(r.get("mba_marketing_consent", "")).lower() == "true"
        and str(r.get("share_with_client", "")).lower() == "true"
        and (r.get("email") or r.get("mobile_number"))
    ]
    fully_verified = [
        r for r in marketing
        if all(str(r.get(k, "")).lower() == "true" for k in (
            "email_owner_verified", "phone_owner_verified", "email_consent", "phone_consent"
        ))
    ]
    write_csv(master_path, master)
    write_csv(output_dir / "new_records.csv", new_records)
    write_csv(output_dir / "student_candidates.csv", students)
    write_csv(output_dir / "mba_marketing_candidates.csv", marketing)
    write_csv(output_dir / "fully_verified_candidates.csv", fully_verified)
    write_csv(output_dir / "duplicates.csv", duplicates, ["record_id", "duplicate_of", "match_key", "source_id"])
    write_csv(output_dir / "quarantine.csv", quarantined)

    report = {
        "generated_at": utc_now(),
        "records_scanned_this_run": total_scanned,
        "existing_master_records": len(existing),
        "new_unique_records": len(new_records),
        "master_records_total": len(master),
        "student_candidates_this_run": student_this_run,
        "student_candidates_total": len(students),
        "mba_marketing_candidates_this_run": marketing_this_run,
        "mba_marketing_candidates_total": len(marketing),
        "fully_verified_candidates_this_run": verified_this_run,
        "fully_verified_candidates_total": len(fully_verified),
        "duplicates_this_run": len(duplicates),
        "quarantined_this_run": len(quarantined),
        "sources": source_report,
        "important_note": "Student classification requires explicit degree, college, university and graduation year. Provider status labels and phone format checks are not proof of contact ownership."
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "run_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Import permitted prospect datasets; no profile scraping.")
    parser.add_argument("--registry", default="config/source_registry.json")
    parser.add_argument("--base-dir", default=".")
    parser.add_argument("--output-dir", default="output/prospect_engine")
    parser.add_argument("--log-level", default="INFO")
    args = parser.parse_args(argv)
    logging.basicConfig(level=getattr(logging, args.log_level.upper(), logging.INFO), format="%(levelname)s %(message)s")
    base = Path(args.base_dir).resolve()
    registry = (base / args.registry).resolve()
    output = (base / args.output_dir).resolve()
    if not registry.exists():
        LOG.error("Source registry not found: %s; copy config/source_registry.example.json first", registry)
        return 2
    try:
        report = run_pipeline(registry, base, output)
    except Exception as exc:
        LOG.exception("Pipeline failed: %s", exc)
        return 1
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
