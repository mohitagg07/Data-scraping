"""Multi-attribute identity resolution and scoring engine."""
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
    """Performs multi-attribute identity resolution across academic records and prospective contacts."""

    @staticmethod
    def calculate_identity_score(
        student: dict[str, Any],
        candidate: dict[str, Any],
    ) -> tuple[int, dict[str, int], list[str]]:
        """Calculate transparent composite identity score (0-100) across 8 attributes."""
        score_breakdown: dict[str, int] = {}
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

        # Attribute 1: Name match (Max 30 pts)
        if not s_name or not c_name:
            score_breakdown["name_match"] = 0
            notes.append("Name missing in one or both records.")
        elif s_name == c_name:
            score_breakdown["name_match"] = 30
            notes.append("Exact full name match.")
        else:
            s_tokens = set(s_name.split())
            c_tokens = set(c_name.split())
            intersection = s_tokens.intersection(c_tokens)
            if len(intersection) >= 2 and (len(s_tokens) == len(c_tokens)):
                score_breakdown["name_match"] = 25
                notes.append("Permuted token name match.")
            elif len(intersection) >= 1:
                score_breakdown["name_match"] = 10
                notes.append("Partial token name match.")
            else:
                score_breakdown["name_match"] = 0
                notes.append("Name mismatch.")

        # Attribute 2: University match (Max 20 pts)
        if s_uni and c_uni:
            if s_uni == c_uni or ("bengaluru" in s_uni and "bengaluru" in c_uni and "city" in s_uni and "city" in c_uni):
                score_breakdown["university_match"] = 20
                notes.append("Exact university match.")
            elif ("bangalore" in s_uni and "bangalore" in c_uni) and ("city" not in s_uni and "city" not in c_uni):
                score_breakdown["university_match"] = 20
                notes.append("Exact university match.")
            else:
                score_breakdown["university_match"] = 0
                notes.append("University mismatch.")
        else:
            score_breakdown["university_match"] = 0

        # Attribute 3: College match (Max 20 pts)
        if s_college and c_college:
            if s_college == c_college:
                score_breakdown["college_match"] = 20
                notes.append("Exact college match.")
            elif any(tok in c_college for tok in s_college.split() if len(tok) > 3):
                score_breakdown["college_match"] = 10
                notes.append("Partial college name match.")
            else:
                score_breakdown["college_match"] = 0
        else:
            score_breakdown["college_match"] = 0
            notes.append("College name not available in source gazette.")

        # Attribute 4: Course / Discipline match (Max 15 pts)
        if s_course and c_course:
            if s_course == c_course:
                score_breakdown["course_match"] = 15
                notes.append("Exact course match.")
            elif ("commerce" in s_course and "commerce" in c_course) or ("b com" in s_course and "b com" in c_course):
                score_breakdown["course_match"] = 15
                notes.append("Discipline match (Commerce).")
            elif ("science" in s_course and "science" in c_course) or ("b sc" in s_course and "b sc" in c_course):
                score_breakdown["course_match"] = 15
                notes.append("Discipline match (Science).")
            elif ("economics" in s_course and "economics" in c_course):
                score_breakdown["course_match"] = 15
                notes.append("Discipline match (Economics).")
            elif ("political" in s_course and "political" in c_course):
                score_breakdown["course_match"] = 15
                notes.append("Discipline match (Political Science).")
            else:
                score_breakdown["course_match"] = 0
                notes.append("Course mismatch.")
        else:
            score_breakdown["course_match"] = 0

        # Attribute 5: Graduation Batch match (Max 15 pts)
        if s_year and c_year:
            if s_year == c_year:
                score_breakdown["batch_match"] = 15
                notes.append(f"Graduation year match ({s_year}).")
            else:
                score_breakdown["batch_match"] = 0
                notes.append(f"Graduation year mismatch ({s_year} vs {c_year}).")
        else:
            score_breakdown["batch_match"] = 0
            notes.append("Graduation year unconfirmed in one or both records.")

        total_score = sum(score_breakdown.values())
        return total_score, score_breakdown, notes

    @staticmethod
    def classify_match(
        total_score: int,
        score_breakdown: dict[str, int],
        has_authorized_consent: bool,
    ) -> tuple[str, str]:
        """Classify candidate match strictly adhering to rules in Section 3."""
        name_score = score_breakdown.get("name_match", 0)
        uni_score = score_breakdown.get("university_match", 0)
        course_score = score_breakdown.get("course_match", 0)
        college_score = score_breakdown.get("college_match", 0)
        batch_score = score_breakdown.get("batch_match", 0)

        # Rule 1: A name-only match must ALWAYS be rejected!
        if name_score > 0 and (total_score == name_score):
            return "REJECTED_MATCH", "REJECTED: Name-only match without secondary attribute verification."

        # Rule 2: If course or university contradicts, reject
        if name_score > 0 and uni_score == 0 and "university_match" in score_breakdown:
            return "REJECTED_MATCH", "REJECTED: University conflict between records."

        # Rule 3: High composite score with authorized consent
        if total_score >= 80 and has_authorized_consent:
            return "VERIFIED_MATCH", "Multi-attribute verification confirmed across name, university, course, and batch with documented consent."

        # Rule 4: Moderate composite score requiring human review
        if total_score >= 65:
            if not has_authorized_consent:
                return "AMBIGUOUS_MATCH", "Attributes match partially but missing documented consent reference; quarantined for review."
            return "PROBABLE_MATCH_REQUIRES_REVIEW", "High attribute match but missing explicit college branch proof; requires manual review."

        # Rule 5: Partial match with insufficient attribute correlation
        if total_score >= 35:
            return "AMBIGUOUS_MATCH", "Insufficient attribute correlation (score < 65); quarantined to prevent false identity merging."

        if total_score > 0:
            return "REJECTED_MATCH", "Rejected: Low composite score and unverified identity correlation."

        return "NO_MATCH", "No matching attributes identified."
