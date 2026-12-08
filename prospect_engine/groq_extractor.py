"""Optional Groq helper for classifying non-personal academic metadata only."""
from __future__ import annotations

import json
import os
import re
from typing import Any

import requests

GROQ_ENDPOINT = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_MODEL = "openai/gpt-oss-20b"


class GroqMetadataError(RuntimeError):
    pass


class GroqMetadataExtractor:
    """Sends only page titles/headings and already-detected academic tokens.

    Never send full page/PDF text, student names, emails, phone numbers,
    roll numbers, registration IDs or individual academic records.
    """

    def __init__(self, api_key: str | None = None, model: str | None = None, session: requests.Session | None = None):
        self.api_key = (api_key or os.getenv("GROQ_API_KEY", "")).strip()
        self.model = (model or os.getenv("GROQ_MODEL", DEFAULT_MODEL)).strip()
        self.session = session or requests.Session()

    @property
    def enabled(self) -> bool:
        return bool(self.api_key and self.model)

    def classify(
        self,
        institution_hint: str,
        title: str,
        headings: list[str],
        detected_programmes: list[str],
        detected_academic_years: list[str],
    ) -> dict[str, Any] | None:
        if not self.enabled:
            return None

        # Keep the prompt constrained to headings and tokens already detected
        # by deterministic code. Never include source body text.
        safe_headings = []
        for item in headings[:20]:
            item = re.sub(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", "[redacted-email]", item, flags=re.I)
            item = re.sub(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{9}(?!\d)", "[redacted-phone]", item)
            safe_headings.append(item[:180])

        payload = {
            "institution_hint": institution_hint[:160],
            "page_title": title[:200],
            "headings": safe_headings,
            "programmes_already_detected": detected_programmes,
            "academic_years_already_detected": detected_academic_years,
        }
        system = (
            "Classify non-personal higher-education metadata. Return JSON only with keys "
            "document_type and institution. document_type must be one of course_catalog, "
            "affiliation_directory, academic_calendar, examination_notice, other. "
            "Do not output student names, staff names, email addresses, phone numbers, "
            "roll numbers, application IDs or any individual-level record. "
            "The institution must equal institution_hint or be an exact institution name "
            "appearing in page_title/headings. Do not infer missing facts."
        )
        try:
            response = self.session.post(
                GROQ_ENDPOINT,
                headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                json={
                    "model": self.model,
                    "temperature": 0,
                    "max_completion_tokens": 250,
                    "response_format": {"type": "json_object"},
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
                    ],
                },
                timeout=40,
            )
            if response.status_code == 429:
                raise GroqMetadataError("Groq rate limit reached; deterministic extraction remains available")
            response.raise_for_status()
            body = response.json()
            content = body["choices"][0]["message"]["content"]
            result = json.loads(content)
            if not isinstance(result, dict):
                return None
        except (requests.RequestException, KeyError, ValueError, TypeError) as exc:
            raise GroqMetadataError(f"Groq metadata classification failed: {exc}") from exc

        allowed_types = {
            "course_catalog", "affiliation_directory", "academic_calendar",
            "examination_notice", "other",
        }
        document_type = str(result.get("document_type") or "other").strip().lower()
        if document_type not in allowed_types:
            document_type = "other"

        institution = str(result.get("institution") or "").strip()
        permitted_text = " ".join([institution_hint, title, *safe_headings]).casefold()
        if institution and institution.casefold() not in permitted_text:
            institution = institution_hint
        return {"document_type": document_type, "institution": institution or institution_hint}
