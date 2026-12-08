"""Read leads submitted through forms owned by the authenticated LinkedIn account.

This is not a LinkedIn profile search or scraping client. Access requires
Lead Sync approval, a token with the required scope and an authorised owner role.
"""
from __future__ import annotations

import os
from typing import Any, Iterator
from datetime import datetime, timezone

import requests

API_ROOT = "https://api.linkedin.com/rest/leadFormResponses"


class LinkedInLeadSyncError(RuntimeError):
    pass


def _extract_answer(value: Any) -> str:
    if isinstance(value, (str, int, float)) and not isinstance(value, bool):
        return str(value).strip()
    if isinstance(value, list):
        return "; ".join(x for x in (_extract_answer(v) for v in value) if x)
    if isinstance(value, dict):
        for key in ("answer", "email", "emailAddress", "phoneNumber", "text", "value", "url"):
            if key in value:
                found = _extract_answer(value[key])
                if found:
                    return found
        for item in value.values():
            found = _extract_answer(item)
            if found:
                return found
    return ""


def _answer_map(response: dict[str, Any]) -> dict[str, str]:
    answers = response.get("formResponse", {}).get("answers", [])
    mapped = {}
    for item in answers:
        if isinstance(item, dict) and item.get("questionId") is not None:
            mapped[str(item["questionId"])] = _extract_answer(item.get("answerDetails", {}))
    return mapped


def _consent_map(response: dict[str, Any]) -> dict[str, bool]:
    mapped = {}
    for item in response.get("formResponse", {}).get("consentResponses", []):
        if isinstance(item, dict) and item.get("consentId") is not None:
            mapped[str(item["consentId"])] = item.get("accepted") is True
    return mapped


class LinkedInLeadSyncClient:
    def __init__(self, access_token: str, version: str, session: requests.Session | None = None) -> None:
        if not access_token.strip():
            raise LinkedInLeadSyncError("LINKEDIN_ACCESS_TOKEN is required")
        if not version or len(version) != 6 or not version.isdigit():
            raise LinkedInLeadSyncError("LINKEDIN_VERSION must be a supported YYYYMM Marketing API version")
        self.session = session or requests.Session()
        self.headers = {
            "Authorization": f"Bearer {access_token}",
            "Linkedin-Version": version,
            "X-Restli-Protocol-Version": "2.0.0",
            "Content-Type": "application/json",
        }

    def iter_responses(self, owner_urn: str, lead_type: str, page_size: int = 100) -> Iterator[dict[str, Any]]:
        if not owner_urn.startswith(("urn:li:sponsoredAccount:", "urn:li:organization:")):
            raise LinkedInLeadSyncError("owner_urn must be an authorised sponsoredAccount or organization URN")
        if lead_type not in {"SPONSORED", "EVENT", "COMPANY", "ORGANIZATION_PRODUCT"}:
            raise LinkedInLeadSyncError("Unsupported lead_type")
        start = 0
        while True:
            owner_type = "sponsoredAccount" if "sponsoredAccount" in owner_urn else "organization"
            params = {
                "q": "owner",
                "owner": f"({owner_type}:{owner_urn})",
                "leadType": f"(leadType:{lead_type})",
                "limitedToTestLeads": "false",
                "start": start,
                "count": page_size,
            }
            try:
                response = self.session.get(API_ROOT, headers=self.headers, params=params, timeout=30)
            except requests.RequestException as exc:
                raise LinkedInLeadSyncError(f"LinkedIn request failed: {exc}") from exc
            if response.status_code in (401, 403):
                raise LinkedInLeadSyncError("LinkedIn rejected the token/access; check Lead Sync approval, scope and owner roles")
            response.raise_for_status()
            payload = response.json()
            elements = payload.get("elements", [])
            if not elements:
                break
            for item in elements:
                if isinstance(item, dict) and item.get("testLead") is not True:
                    yield item
            paging = payload.get("paging", {})
            count = int(paging.get("count", len(elements)) or len(elements))
            total = paging.get("total")
            start += count
            if len(elements) < page_size or (isinstance(total, int) and start >= total):
                break


def to_raw_record(response: dict[str, Any], source: dict[str, Any]) -> dict[str, Any]:
    answers = _answer_map(response)
    question_ids = source.get("field_question_ids", {})
    consents = _consent_map(response)
    consent_ids = source.get("consent_ids", {})

    def answer(field: str) -> str:
        question_id = question_ids.get(field)
        return answers.get(str(question_id), "") if question_id is not None else ""

    def consent(field: str) -> bool:
        consent_id = consent_ids.get(field)
        return consents.get(str(consent_id), False) if consent_id is not None else False

    full_name = answer("full_name") or " ".join(
        part for part in (answer("first_name"), answer("last_name")) if part
    )
    submitted_at = response.get("submittedAt", "")
    try:
        # LinkedIn Lead Sync timestamps are Unix milliseconds.
        consent_captured_at = datetime.fromtimestamp(
            int(submitted_at) / 1000, tz=timezone.utc
        ).isoformat(timespec="seconds")
    except (TypeError, ValueError, OSError):
        consent_captured_at = ""
    lead_id = str(response.get("id", ""))
    return {
        "full_name": full_name,
        "email": answer("email"),
        "mobile_number": answer("mobile_number"),
        "degree": answer("degree"),
        "college_name": answer("college_name"),
        "university": answer("university"),
        "graduation_year": answer("graduation_year"),
        "job_title": answer("job_title"),
        "mba_marketing_consent": consent("mba_marketing"),
        "email_consent": consent("email"),
        "phone_consent": consent("phone"),
        "email_owner_verified": False,
        "phone_owner_verified": False,
        "provider_email_status": "submitted_in_linkedin_lead_form",
        "provider_phone_status": "submitted_in_linkedin_lead_form",
        "source_record_id": lead_id,
        "source_updated_at": str(submitted_at),
        "consent_captured_at": consent_captured_at,
        "consent_version": str(source.get("consent_version", "")),
        "consent_evidence_reference": f"linkedin_lead_response:{lead_id}" if lead_id else "",
    }


def fetch_linkedin_source(source: dict[str, Any]) -> list[dict[str, Any]]:
    token = os.environ.get("LINKEDIN_ACCESS_TOKEN", "")
    version = os.environ.get("LINKEDIN_VERSION", "")
    client = LinkedInLeadSyncClient(token, version)
    return [
        to_raw_record(item, source)
        for item in client.iter_responses(
            str(source.get("owner_urn", "")),
            str(source.get("lead_type", "SPONSORED")),
        )
    ]
