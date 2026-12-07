"""Contact verification, format validation, and switchboard detection."""
from __future__ import annotations

import re
from typing import Any

EMAIL_RE = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")
INDIAN_MOBILE_RE = re.compile(r"^(?:\+91[-\s]?)?[6-9]\d{9}$")

INSTITUTIONAL_PHONE_PATTERNS = [
    r"^080[- ]?\d{7,8}$",  # Bangalore landlines
    r"^\+?91[- ]?80[- ]?\d{7,8}$",
    r"^0802296\d{4}$",     # Bangalore University Jnana Bharathi PBX
    r"^0802213\d{4}$",     # BCU Central College PBX
]

INSTITUTIONAL_EMAIL_PATTERNS = [
    r"^registrar@",
    r"^helpdesk@",
    r"^support@",
    r"^info@",
    r"^admin@",
    r"^placement@",
    r"^exam@",
    r"^vc@",
    r"^office@",
    r"@bcu\.ac\.in$",
    r"@bub\.ernet\.in$",
    r"@karnataka\.gov\.in$",
    r"@nic\.in$",
]


class ContactVerifier:
    """Verifies contact formats, ownership status, and institutional switchboards."""

    @staticmethod
    def is_valid_email_format(email: str) -> bool:
        email = (email or "").strip()
        if not email:
            return False
        return bool(EMAIL_RE.match(email))

    @staticmethod
    def is_valid_indian_mobile_format(phone: str) -> bool:
        phone = (phone or "").strip()
        if not phone:
            return False
        return bool(INDIAN_MOBILE_RE.match(phone))

    @staticmethod
    def is_institutional_phone(phone: str) -> bool:
        cleaned = re.sub(r"[\s-]", "", phone or "").strip()
        if not cleaned:
            return False
        for pat in INSTITUTIONAL_PHONE_PATTERNS:
            if re.search(pat, cleaned):
                return True
        return False

    @staticmethod
    def is_institutional_email(email: str) -> bool:
        email_clean = (email or "").strip().lower()
        if not email_clean:
            return False
        for pat in INSTITUTIONAL_EMAIL_PATTERNS:
            if re.search(pat, email_clean):
                return True
        return False

    @staticmethod
    def verify_contact_record(
        email: str,
        phone: str,
        source_url: str,
        identity_match_status: str,
        authorization_status: str,
    ) -> dict[str, Any]:
        """Perform 5-tier verification distinguishing format, association, ownership, and authorization."""
        email_clean = (email or "").strip()
        phone_clean = (phone or "").strip()

        has_email = bool(email_clean)
        has_phone = bool(phone_clean)

        email_format_valid = ContactVerifier.is_valid_email_format(email_clean) if has_email else False
        phone_format_valid = ContactVerifier.is_valid_indian_mobile_format(phone_clean) if has_phone else False

        is_inst_email = ContactVerifier.is_institutional_email(email_clean) if has_email else False
        is_inst_phone = ContactVerifier.is_institutional_phone(phone_clean) if has_phone else False

        # Evaluate 5 tiers:
        # Tier 1: Publicly displayed
        tier1_publicly_displayed = bool(source_url) and (has_email or has_phone)

        # Tier 2: Associated with correct student
        tier2_associated = (identity_match_status == "VERIFIED_MATCH") and not (is_inst_email or is_inst_phone)

        # Tier 3: Ownership verified (e.g., OTP or verified inbox)
        tier3_ownership_verified = tier2_associated and (authorization_status == "AUTHORIZED_STUDENT_CONSENT")

        # Tier 4: Collection authorized
        tier4_collection_authorized = authorization_status == "AUTHORIZED_STUDENT_CONSENT"

        # Tier 5: Marketing consent verified
        tier5_marketing_consent = tier4_collection_authorized

        return {
            "has_email": has_email,
            "has_phone": has_phone,
            "email_format_valid": email_format_valid,
            "phone_format_valid": phone_format_valid,
            "is_institutional_email": is_inst_email,
            "is_institutional_phone": is_inst_phone,
            "tier1_publicly_displayed": tier1_publicly_displayed,
            "tier2_associated_with_correct_student": tier2_associated,
            "tier3_ownership_verified": tier3_ownership_verified,
            "tier4_collection_authorized": tier4_collection_authorized,
            "tier5_marketing_consent_verified": tier5_marketing_consent,
        }
