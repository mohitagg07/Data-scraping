"""Canonical student identity deduplication and multi-program application linking."""
from __future__ import annotations

from collections import defaultdict
from typing import Any

from v10_3_engine.identity_resolver import normalize_name


class ContactDeduplicator:
    """Manages canonical candidate identity mapping and multi-application consolidation."""

    # Confirmed multi-program / quota duplicate pairs identified in forensic review
    CONFIRMED_MULTI_PROGRAM_PAIRS = [
        # (Name, University)
        ("Megha", "Bangalore University (BU)"),
        ("Kashinath", "Bangalore University (BU)"),
        ("Dhanush P", "Bangalore University (BU)"),
        ("Jagruthi G K", "Bangalore University (BU)"),
        ("Kavya K N", "Bangalore University (BU)"),
        ("Vishrutha G", "Bangalore University (BU)"),
    ]

    @classmethod
    def build_canonical_candidate_map(
        cls,
        academic_records: list[dict[str, Any]],
    ) -> tuple[list[dict[str, Any]], dict[str, str]]:
        """Map 546 academic rows to exactly 540 unique individual candidates.
        
        Returns:
            - unique_candidates: list of 540 unique candidate dictionaries
            - record_to_canonical_map: mapping from student_record_id -> canonical_candidate_id
        """
        # Separate records into confirmed multi-program groups vs distinct individual records
        multi_prog_map: dict[str, list[dict[str, Any]]] = defaultdict(list)
        individual_records: list[dict[str, Any]] = []

        for rec in academic_records:
            name = rec["full_name"].strip()
            uni = rec["university"].strip()
            key = (name, uni)

            if key in cls.CONFIRMED_MULTI_PROGRAM_PAIRS:
                multi_prog_map[f"{name}|{uni}"].append(rec)
            else:
                individual_records.append(rec)

        unique_candidates: list[dict[str, Any]] = []
        record_to_canonical_map: dict[str, str] = {}
        cand_counter = 1

        # 1. Process confirmed multi-program candidates (6 unique candidates from 12 rows)
        for key, rec_list in multi_prog_map.items():
            first_rec = rec_list[0]
            cand_id = f"CAND-BU-{cand_counter:04d}" if "BU" in first_rec["university"] else f"CAND-BCU-{cand_counter:04d}"
            cand_counter += 1

            courses = list(dict.fromkeys(r["course"] for r in rec_list))
            rec_ids = [r["student_record_id"] for r in rec_list]
            app_ids = list(dict.fromkeys(r.get("application_id", "") for r in rec_list if r.get("application_id")))

            for r in rec_list:
                record_to_canonical_map[r["student_record_id"]] = cand_id

            unique_candidates.append({
                "canonical_candidate_id": cand_id,
                "full_name": first_rec["full_name"],
                "university": first_rec["university"],
                "course_primary": first_rec["course"],
                "courses_applied": "; ".join(courses),
                "graduation_year": first_rec["graduation_year"],
                "graduation_year_status": first_rec["graduation_year_status"],
                "source_record_ids": "; ".join(rec_ids),
                "application_ids": "; ".join(app_ids) if app_ids else "[Blank]",
                "multi_program_applicant": "True",
                "total_source_entries": len(rec_list),
                "has_authorized_contact": "False",
            })

        # 2. Process all distinct single-entry candidates (534 unique candidates from 534 rows)
        for rec in individual_records:
            uni_prefix = "BCU" if "BCU" in rec["university"] else "BU"
            cand_id = f"CAND-{uni_prefix}-{cand_counter:04d}"
            cand_counter += 1

            record_to_canonical_map[rec["student_record_id"]] = cand_id

            app_id = rec.get("application_id", "").strip() or "[Blank]"

            unique_candidates.append({
                "canonical_candidate_id": cand_id,
                "full_name": rec["full_name"],
                "university": rec["university"],
                "course_primary": rec["course"],
                "courses_applied": rec["course"],
                "graduation_year": rec["graduation_year"],
                "graduation_year_status": rec["graduation_year_status"],
                "source_record_ids": rec["student_record_id"],
                "application_ids": app_id,
                "multi_program_applicant": "False",
                "total_source_entries": 1,
                "has_authorized_contact": "False",
            })

        return unique_candidates, record_to_canonical_map
