"""Deterministic normalisers for explicitly consented contact imports."""
from __future__ import annotations

import hashlib
import re
from typing import Any

EMAIL_RE = re.compile(
    r"^[A-Z0-9.!#$%&'*+/=?^_`{|}~-]+@"
    r"[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?"
    r"(?:\.[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?)+$",
    re.IGNORECASE,
)

GENERIC_MAILBOXES = {
    "admin", "admissions", "admission", "alumni", "career", "careers",
    "contact", "enquiry", "enquiries", "exam", "examination", "help",
    "hr", "info", "mail", "office", "placement", "placements",
    "principal", "registrar", "support", "tpo", "webmaster", "noreply",
    "no-reply", "do-not-reply",
}


def truthy(value: Any) -> bool:
    return str(value or "").strip().casefold() in {
        "1", "true", "yes", "y", "accepted", "granted", "opted_in", "consented"
    }


def normalize_email(value: Any) -> str:
    email = str(value or "").strip().lower()
    if email.startswith("mailto:"):
        email = email[7:]
    if len(email) > 254 or not EMAIL_RE.fullmatch(email):
        return ""
    local, _, domain = email.partition("@")
    if len(local) > 64 or not domain or ".." in email:
        return ""
    return email


def email_looks_institutional(value: Any) -> bool:
    email = normalize_email(value)
    if not email:
        return False
    local = email.split("@", 1)[0]
    token = re.split(r"[._+-]", local, maxsplit=1)[0]
    return local in GENERIC_MAILBOXES or token in GENERIC_MAILBOXES


def normalize_indian_mobile(value: Any) -> str:
    raw = str(value or "").strip()
    digits = re.sub(r"\D", "", raw)
    if digits.startswith("0091") and len(digits) == 14:
        digits = digits[4:]
    elif digits.startswith("91") and len(digits) == 12:
        digits = digits[2:]
    elif digits.startswith("0") and len(digits) == 11:
        digits = digits[1:]
    if len(digits) != 10 or digits[0] not in "6789":
        return ""
    return digits


def normalize_year(value: Any) -> str:
    raw = str(value or "").strip()
    short = re.fullmatch(r"(\d{2})\.0", raw)
    if short:
        raw = "20" + short.group(1)
    else:
        full = re.fullmatch(r"(20\d{2})(?:\.0)?", raw)
        if not full:
            return ""
        raw = full.group(1)
    year = int(raw)
    if year < 2000 or year > 2040:
        return ""
    return str(year)


def normalise_text(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "").strip()).casefold()


def contact_fingerprint(channel: str, value: Any) -> str:
    """Stable SHA-256 key for local duplicate/suppression matching; never reversible."""
    channel = channel.strip().lower()
    if channel == "email":
        normalized = normalize_email(value)
    elif channel == "phone":
        normalized = normalize_indian_mobile(value)
    else:
        raise ValueError("channel must be 'email' or 'phone'")
    if not normalized:
        return ""
    return hashlib.sha256(f"{channel}:{normalized}".encode("utf-8")).hexdigest()
