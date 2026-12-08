"""Deterministic cross-source identity resolution for permitted imports."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable

from .normalization import (
    contact_fingerprint, normalise_text, normalize_email, normalize_indian_mobile,
)


@dataclass(frozen=True)
class IdentityDecision:
    status: str  # new | duplicate | conflict | review
    matched_record_id: str = ""
    reason: str = ""
    match_keys: tuple[str, ...] = ()


def identifier_keys(record: dict[str, Any]) -> set[str]:
    keys: set[str] = set()
    email = normalize_email(record.get("email"))
    phone = normalize_indian_mobile(record.get("mobile_number"))
    source_id = str(record.get("source_id") or "").strip()
    source_record_id = str(record.get("source_record_id") or "").strip()

    if email:
        keys.add("email:" + contact_fingerprint("email", email))
    if phone:
        keys.add("phone:" + contact_fingerprint("phone", phone))
    if source_id and source_record_id:
        keys.add(f"source_record:{source_id}:{source_record_id}")
    return keys


def academic_profile_key(record: dict[str, Any]) -> str:
    """Review-only key; an academic profile alone is never auto-merged."""
    fields = (
        normalise_text(record.get("full_name")),
        normalise_text(record.get("degree")),
        normalise_text(record.get("college_name")),
        normalise_text(record.get("university")),
        str(record.get("graduation_year") or "").strip(),
    )
    if not all(fields):
        return ""
    return "|".join(fields)


def resolve_identity(
    candidate: dict[str, Any],
    existing_records: Iterable[dict[str, Any]],
) -> IdentityDecision:
    records = list(existing_records)
    candidate_keys = identifier_keys(candidate)
    profile_key = academic_profile_key(candidate)
    matched: dict[str, set[str]] = {}

    for existing in records:
        record_id = str(existing.get("record_id") or "")
        if not record_id:
            continue
        for key in identifier_keys(existing) & candidate_keys:
            matched.setdefault(record_id, set()).add(key)

    if len(matched) > 1:
        all_keys = tuple(sorted(key for keys in matched.values() for key in keys))
        return IdentityDecision(
            "conflict",
            reason="email_phone_or_source_id_point_to_different_records",
            match_keys=all_keys,
        )

    if len(matched) == 1:
        record_id, keys = next(iter(matched.items()))
        old = next(r for r in records if str(r.get("record_id") or "") == record_id)
        old_name = normalise_text(old.get("full_name"))
        new_name = normalise_text(candidate.get("full_name"))
        if old_name and new_name and old_name != new_name:
            return IdentityDecision(
                "conflict", record_id,
                "same_contact_identifier_but_different_person_name",
                tuple(sorted(keys)),
            )
        for field in ("degree", "college_name", "university", "graduation_year"):
            left = normalise_text(old.get(field))
            right = normalise_text(candidate.get(field))
            if left and right and left != right:
                return IdentityDecision(
                    "conflict", record_id,
                    f"same_contact_identifier_but_conflicting_{field}",
                    tuple(sorted(keys)),
                )
        old_email = normalize_email(old.get("email"))
        new_email = normalize_email(candidate.get("email"))
        old_phone = normalize_indian_mobile(old.get("mobile_number"))
        new_phone = normalize_indian_mobile(candidate.get("mobile_number"))
        if old_email and new_email and old_email != new_email:
            return IdentityDecision(
                "conflict", record_id,
                "same_contact_identifier_but_conflicting_other_contact",
                tuple(sorted(keys)),
            )
        if old_phone and new_phone and old_phone != new_phone:
            return IdentityDecision(
                "conflict", record_id,
                "same_contact_identifier_but_conflicting_other_contact",
                tuple(sorted(keys)),
            )
        return IdentityDecision("duplicate", record_id, "exact_identifier_match", tuple(sorted(keys)))

    if profile_key:
        for existing in records:
            if academic_profile_key(existing) == profile_key:
                return IdentityDecision(
                    "review",
                    str(existing.get("record_id") or ""),
                    "same_academic_profile_but_no_shared_contact_identifier",
                )
    return IdentityDecision("new", reason="no_existing_identifier_match")
