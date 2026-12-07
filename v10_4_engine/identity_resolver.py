"""V10.4 Eight-Attribute Identity Resolution and Scoring Engine.

Implements transparent, mathematically verifiable composite identity scoring (0-100)
across 8 distinct attributes to determine whether a contact record belongs to an academic student.
"""
from __future__ import annotations

import re
from typing import Any


def normalize_string(val: Any) -> str:
    val = "" if val is None else str(val)
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", val.casefold())).strip()


def normalize_name(name: str) -> str:
    clean = re.sub(r"\s+", " ", str(name or "")).strip().casefold()
    clean = re.sub(r"[.\"`|*]", " ", clean)
    words = clean.split()
    return " ".join(words)


class IdentityResolver:
    """True 8-Attribute Identity Resolution Engine adhering strictly to V10.4 audit standards."""

    # Attribute weight ceilings summing to 100 points
    WEIGHT_NAME = 25
    WEIGHT_UNIVERSITY = 20
    WEIGHT_COLLEGE = 15
    WEIGHT_COURSE = 15
    WEIGHT_BATCH = 10
    WEIGHT_PROVENANCE = 5
    WEIGHT_IDENTIFIER = 5
    WEIGHT_CONSENT = 5

    @classmethod
    def calculate_identity_score(
        cls,
        student: dict[str, Any],
        candidate: dict[str, Any],
    ) -> tuple[int, dict[str, int], list[str]]:
        """Calculate transparent composite identity score (0-100) across all 8 attributes.

        Returns:
            - total_score: int (0 to 100)
            - score_breakdown: dict mapping each of the 8 attribute names to points awarded
            - notes: list of audit justification notes
        """
        score_breakdown: dict[str, int] = {
            "name_score": 0,
            "university_score": 0,
            "college_score": 0,
            "course_score": 0,
            "batch_score": 0,
            "provenance_score": 0,
            "identifier_score": 0,
            "consent_score": 0,
        }
        notes: list[str] = []

        s_name = normalize_name(student.get("full_name", ""))
        c_name = normalize_name(candidate.get("full_name") or candidate.get("student_name", ""))

        s_uni = normalize_string(student.get("university", ""))
        c_uni = normalize_string(candidate.get("university", ""))

        s_college = normalize_string(student.get("college_name", ""))
        c_college = normalize_string(candidate.get("college_name", ""))

        s_course = normalize_string(student.get("course") or student.get("programme", ""))
        c_course = normalize_string(candidate.get("course") or candidate.get("programme", ""))

        s_year = str(student.get("graduation_year", "")).strip()
        c_year = str(candidate.get("graduation_year", "")).strip()

        # Attribute 1: Student Name Match (Max 25 pts)
        if not s_name or not c_name:
            score_breakdown["name_score"] = 0
            notes.append("Name missing in one or both records.")
        elif s_name == c_name:
            score_breakdown["name_score"] = cls.WEIGHT_NAME  # 25
            notes.append(f"Exact full name match ('{s_name}').")
        else:
            s_tokens = set(s_name.split())
            c_tokens = set(c_name.split())
            intersection = s_tokens.intersection(c_tokens)
            if len(intersection) >= 2 and (len(s_tokens) == len(c_tokens)):
                score_breakdown["name_score"] = 20
                notes.append("Permuted token name match.")
            elif len(intersection) >= 1:
                score_breakdown["name_score"] = 10
                notes.append("Partial token name match.")
            else:
                score_breakdown["name_score"] = 0
                notes.append("Name mismatch.")

        # Attribute 2: University Affiliation Match (Max 20 pts)
        if s_uni and c_uni:
            is_s_bcu = "city" in s_uni or "bcu" in s_uni
            is_c_bcu = "city" in c_uni or "bcu" in c_uni
            is_s_bu = ("bangalore" in s_uni or "bu" in s_uni) and not is_s_bcu
            is_c_bu = ("bangalore" in c_uni or "bu" in c_uni) and not is_c_bcu

            if (is_s_bcu and is_c_bcu) or (is_s_bu and is_c_bu):
                score_breakdown["university_score"] = cls.WEIGHT_UNIVERSITY  # 20
                notes.append("Exact university match.")
            else:
                score_breakdown["university_score"] = 0
                notes.append(f"University mismatch ({s_uni} vs {c_uni}).")
        else:
            score_breakdown["university_score"] = 0
            notes.append("University missing in candidate record.")

        # Attribute 3: College Name Match (Max 15 pts)
        if s_college and c_college:
            if s_college == c_college:
                score_breakdown["college_score"] = cls.WEIGHT_COLLEGE  # 15
                notes.append("Exact college match.")
            elif any(tok in c_college for tok in s_college.split() if len(tok) > 3):
                score_breakdown["college_score"] = 8
                notes.append("Partial college name match.")
            else:
                score_breakdown["college_score"] = 0
                notes.append("College name mismatch.")
        else:
            score_breakdown["college_score"] = 0
            notes.append("College name not available in source gazette.")

        # Attribute 4: Course / Discipline Match (Max 15 pts)
        if s_course and c_course:
            if s_course == c_course:
                score_breakdown["course_score"] = cls.WEIGHT_COURSE  # 15
                notes.append("Exact course match.")
            elif ("commerce" in s_course and "commerce" in c_course) or ("b com" in s_course and "b com" in c_course):
                score_breakdown["course_score"] = 10
                notes.append("Discipline match (Commerce).")
            elif ("science" in s_course and "science" in c_course) or ("b sc" in s_course and "b sc" in c_course):
                score_breakdown["course_score"] = 10
                notes.append("Discipline match (Science).")
            elif ("economics" in s_course and "economics" in c_course):
                score_breakdown["course_score"] = 10
                notes.append("Discipline match (Economics).")
            elif ("arts" in s_course and "arts" in c_course) or ("b a" in s_course and "b a" in c_course):
                score_breakdown["course_score"] = 10
                notes.append("Discipline match (Arts).")
            else:
                score_breakdown["course_score"] = 0
                notes.append("Course mismatch.")
        else:
            score_breakdown["course_score"] = 0
            notes.append("Course missing in candidate record.")

        # Attribute 5: Graduation Batch Match (Max 10 pts)
        if s_year and c_year:
            if s_year == c_year:
                score_breakdown["batch_score"] = cls.WEIGHT_BATCH  # 10
                notes.append(f"Graduation batch match ({s_year}).")
            else:
                score_breakdown["batch_score"] = 0
                notes.append(f"Graduation batch mismatch ({s_year} vs {c_year}).")
        else:
            score_breakdown["batch_score"] = 0
            notes.append("Graduation year unconfirmed in one or both records.")

        # Attribute 6: Source Provenance Match (Max 5 pts)
        # Evaluates provenance integrity (official university gazette, institutional MoU, or client opt-in)
        c_provenance = candidate.get("provenance_source") or candidate.get("source_channel") or candidate.get("contact_source", "")
        c_prov_clean = str(c_provenance).lower()
        if "opt-in" in c_prov_clean or "mou" in c_prov_clean or "partnership" in c_prov_clean or "authorized_registration" in c_prov_clean:
            score_breakdown["provenance_score"] = cls.WEIGHT_PROVENANCE  # 5
            notes.append("Documented authorized institutional or opt-in provenance.")
        elif "official gazette" in c_prov_clean or "university portal" in c_prov_clean:
            score_breakdown["provenance_score"] = 3
            notes.append("Official public gazette provenance (non-consented for marketing).")
        else:
            score_breakdown["provenance_score"] = 0
            notes.append("Untrusted, secondary, or fixture provenance.")

        # Attribute 7: Unique Institutional Identifier Match (Max 5 pts)
        # Evaluates matching application_id, registration_number, or roll_no
        s_app_id = str(student.get("application_id", "")).strip().lower()
        c_app_id = str(candidate.get("application_id") or candidate.get("registration_number", "")).strip().lower()
        if s_app_id and c_app_id and s_app_id != "[blank]" and c_app_id != "[blank]":
            if s_app_id == c_app_id:
                score_breakdown["identifier_score"] = cls.WEIGHT_IDENTIFIER  # 5
                notes.append(f"Exact institutional identifier match ({s_app_id}).")
            else:
                score_breakdown["identifier_score"] = 0
                notes.append("Institutional identifier mismatch.")
        else:
            score_breakdown["identifier_score"] = 0
            notes.append("Unique institutional identifier missing or unverified.")

        # Attribute 8: Purpose-Specific Consent Verification (Max 5 pts)
        # Evaluates compliance under DPDPA 2023 Section 6 for educational course marketing
        c_consent = candidate.get("has_authorized_consent") or candidate.get("consent_verified")
        c_purpose = str(candidate.get("consent_purpose", "")).lower()
        if str(c_consent).lower() in ("true", "yes", "1") and ("course" in c_purpose or "marketing" in c_purpose or "counseling" in c_purpose):
            score_breakdown["consent_score"] = cls.WEIGHT_CONSENT  # 5
            notes.append("Verified DPDPA 2023 student consent for educational course marketing.")
        elif "recruitment" in c_purpose or "hiring" in c_purpose:
            score_breakdown["consent_score"] = 0
            notes.append("Consent restricted to recruitment/hiring; cannot be repurposed for edtech marketing.")
        else:
            score_breakdown["consent_score"] = 0
            notes.append("No valid DPDPA 2023 marketing consent on record.")

        total_score = sum(score_breakdown.values())
        return total_score, score_breakdown, notes

    @classmethod
    def classify_match(
        cls,
        total_score: int,
        score_breakdown: dict[str, int],
        has_authorized_consent: bool,
    ) -> tuple[str, str]:
        """Classify candidate match strictly adhering to V10.4 audit standards.

        Returns:
            - classification: 'VERIFIED_MATCH', 'AMBIGUOUS_QUARANTINE', or 'REJECTED_MATCH'
            - rationale: explicit human-readable justification string
        """
        name_score = score_breakdown.get("name_score", 0)
        uni_score = score_breakdown.get("university_score", 0)
        consent_score = score_breakdown.get("consent_score", 0)

        # Rule 1: A name-only match must ALWAYS be rejected
        if name_score > 0 and (total_score == name_score):
            return "REJECTED_MATCH", "REJECTED: Name-only match without secondary attribute verification."

        # Rule 2: If university contradicts, reject unconditionally
        if name_score > 0 and uni_score == 0:
            return "REJECTED_MATCH", "REJECTED: University conflict between records."

        # Rule 3: High composite score with authorized consent -> VERIFIED_MATCH
        if total_score >= 80 and consent_score > 0 and has_authorized_consent:
            return "VERIFIED_MATCH", "Multi-attribute verification confirmed across 8 attributes with documented DPDPA consent."

        # Rule 4: High score but lacking consent -> AMBIGUOUS_QUARANTINE
        if total_score >= 80 and not has_authorized_consent:
            return "AMBIGUOUS_QUARANTINE", "QUARANTINE: High attribute match score (>=80), but lacks affirmative student marketing consent under DPDPA 2023."

        # Rule 5: Moderate composite score (60-79) -> AMBIGUOUS_QUARANTINE
        if total_score >= 60:
            return "AMBIGUOUS_QUARANTINE", f"QUARANTINE: Moderate composite score ({total_score}/100); requires manual resolver verification."

        # Rule 6: Score < 60 -> REJECTED_MATCH
        return "REJECTED_MATCH", f"REJECTED: Insufficient identity match score ({total_score}/100); fails confidence threshold."
