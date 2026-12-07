"""V10.5 Consent, Regulatory Alignment & Statutory Audit Manager.

Incorporates Indian Government Notification G.S.R. 843(E) dated 13 November 2025:
- DPDPA Section 6(9) scheduled commencement: 13 November 2026
- DPDPA Section 6(1)–(8), (10) & Section 8 scheduled commencement: 13 May 2027
Current Enforceable Regulatory Architecture (as of October 2026):
- Information Technology Act, 2000 (Section 43A) & SPDI Rules, 2011
- TRAI Telecom Commercial Communications Customer Preference Regulations (TCCCPR), 2018
"""
from __future__ import annotations

import re
from typing import Any

RESERVED_DOMAINS = {"example.com", "example.org", "example.net", "test.com", "sample.com", "invalid"}
PLACEHOLDER_PHONE_PREFIXES = ("9876500", "0000000", "1234567", "9999999", "1111111")


class ConsentManager:
    """Evaluates consent validity, purpose limitation, and regulatory compliance."""

    @staticmethod
    def is_reserved_or_fixture_email(email: str) -> bool:
        email = (email or "").strip().lower()
        if not email or "@" not in email:
            return False
        domain = email.split("@")[-1]
        return domain in RESERVED_DOMAINS or domain.endswith(".example")

    @staticmethod
    def is_placeholder_phone(phone: str) -> bool:
        digits = re.sub(r"\D", "", phone or "")
        if not digits:
            return False
        if len(digits) == 12 and digits.startswith("91"):
            digits = digits[2:]
        if len(digits) != 10:
            return True
        for prefix in PLACEHOLDER_PHONE_PREFIXES:
            if digits.startswith(prefix):
                return True
        if len(set(digits)) <= 2:
            return True
        return False

    @staticmethod
    def evaluate_contact_authorization(
        email: str,
        phone: str,
        contact_source: str,
        permission_reference: str,
        permission_basis: str,
        intended_purpose: str = "educational_course_marketing",
    ) -> dict[str, Any]:
        """Evaluate authorization and purpose limitation of a prospective contact."""
        email_clean = (email or "").strip()
        phone_clean = (phone or "").strip()

        # 1. Reserved / placeholder check
        if email_clean and ConsentManager.is_reserved_or_fixture_email(email_clean):
            return {
                "authorized": False,
                "status": "REJECTED_RESERVED_DOMAIN_RFC2606",
                "notes": f"Email domain '{email_clean.split('@')[-1]}' is a reserved RFC 2606 test domain.",
            }

        if phone_clean and ConsentManager.is_placeholder_phone(phone_clean):
            return {
                "authorized": False,
                "status": "REJECTED_PLACEHOLDER_PHONE",
                "notes": f"Phone number '{phone_clean}' is a recognized placeholder sequence.",
            }

        # 2. Public gazette origin check
        src_lower = contact_source.lower()
        if "merit list" in src_lower or "omnibus" in src_lower or "convocation" in src_lower or "rank list" in src_lower:
            return {
                "authorized": False,
                "status": "UNAUTHORIZED_PUBLIC_ACADEMIC_RECORD",
                "notes": "Public academic gazettes do not confer consent for direct marketing outreach.",
            }

        # 3. Purpose limitation check (Recruitment vs Edtech Marketing)
        if ("recruitment" in src_lower or "hiring" in src_lower or "job_portal" in src_lower) and "marketing" in intended_purpose.lower():
            return {
                "authorized": False,
                "status": "REJECTED_PURPOSE_LIMITATION_VIOLATION",
                "notes": "Recruitment platform consent cannot be repurposed for commercial course marketing.",
            }

        # 4. Check for valid documented consent
        if not permission_reference or permission_reference.strip().lower() in ("none", "nan", "", "[blank]"):
            return {
                "authorized": False,
                "status": "REJECTED_MISSING_CONSENT_REFERENCE",
                "notes": "No documented student opt-in reference or signed agreement provided.",
            }

        # Valid authorized contact
        return {
            "authorized": True,
            "status": "AUTHORIZED_STUDENT_CONSENT",
            "notes": f"Documented authorization via {contact_source} (Ref: {permission_reference}, Basis: {permission_basis}).",
        }

    @staticmethod
    def get_compliance_audit_framework() -> list[dict[str, Any]]:
        """Return statutory compliance audit rows with accurate commencement timelines."""
        return [
            {
                "regulatory_domain": "DPDPA 2023 - Section 6 (Consent Architecture)",
                "statutory_mandate": "Processing of digital personal data requires free, specific, informed, unconditional, and unambiguous consent with clear notice.",
                "scheduled_commencement_date": "13 May 2027 (per Notification G.S.R. 843(E))",
                "current_enforceability_status": "PROSPECTIVE_ALIGNMENT_ONLY (Not yet commenced as of October 2026)",
                "application_to_student_data": "Public merit lists published by universities do not constitute consent for third-party commercial marketing or lead generation.",
                "pipeline_implementation": "Architecture designed ahead of time to satisfy future DPDPA 2027 standards. Zero synthetic contacts generated. Unconsented sources rejected.",
                "compliance_status": "PROSPECTIVELY_ALIGNED_FUTURE_READY",
            },
            {
                "regulatory_domain": "DPDPA 2023 - Section 6(1) (Purpose Limitation)",
                "statutory_mandate": "Personal data collected for one specified purpose cannot be processed for incompatible purposes without fresh consent.",
                "scheduled_commencement_date": "13 May 2027 (per Notification G.S.R. 843(E))",
                "current_enforceability_status": "PROSPECTIVE_ALIGNMENT_ONLY",
                "application_to_student_data": "Candidate profiles on hiring portals (Unstop, Superset, Internshala) granted consent for recruitment, NOT for edtech course sales.",
                "pipeline_implementation": "Engine strictly enforces purpose isolation; platform candidate leads are quarantined and cannot be merged into marketing datasets.",
                "compliance_status": "PROSPECTIVELY_ALIGNED_FUTURE_READY",
            },
            {
                "regulatory_domain": "DPDPA 2023 - Section 8 (Data Fiduciary Obligations)",
                "statutory_mandate": "Implement reasonable security safeguards to prevent personal data breach and maintain data accuracy.",
                "scheduled_commencement_date": "13 May 2027 (per Notification G.S.R. 843(E))",
                "current_enforceability_status": "PROSPECTIVE_ALIGNMENT_ONLY",
                "application_to_student_data": "Precludes unverified or synthesized contacts from being attached to genuine student identities.",
                "pipeline_implementation": "Deterministic 8-attribute matching engine rejects name-only matches and separates multi-program records without data corruption.",
                "compliance_status": "PROSPECTIVELY_ALIGNED_FUTURE_READY",
            },
            {
                "regulatory_domain": "TRAI TCCCPR 2018 (Commercial Communications)",
                "statutory_mandate": "Unsolicited commercial calls/SMS to telephone subscribers prohibited without registered scrubbed DND consent, Principal Entity (PE) registration, registered headers, and content templates.",
                "scheduled_commencement_date": "CURRENTLY_ENFORCEABLE",
                "current_enforceability_status": "CURRENTLY_ACTIVE_AND_BINDING",
                "application_to_student_data": "No student phone number can be dialed or messaged without explicit opt-in proof on record and DLT-registered templates.",
                "pipeline_implementation": "Identifies institutional PBX lines and dummy phone numbers; refuses cold enrichment from unconsented web pages; mandates direct student opt-in.",
                "compliance_status": "FULLY_COMPLIANT_ACTIVE_LAW",
            },
            {
                "regulatory_domain": "Information Technology Act 2000 - Section 43A & SPDI Rules 2011",
                "statutory_mandate": "Body corporate possessing sensitive personal data must maintain reasonable security practices and procedures.",
                "scheduled_commencement_date": "CURRENTLY_ENFORCEABLE",
                "current_enforceability_status": "CURRENTLY_ACTIVE_AND_BINDING",
                "application_to_student_data": "Protects student records from unauthorized external harvesting or unauthorized database sales.",
                "pipeline_implementation": "Data provenance is tracked back to official PDF gazettes; no scraping of private directories or unauthorized personal APIs.",
                "compliance_status": "FULLY_COMPLIANT_ACTIVE_LAW",
            },
        ]
