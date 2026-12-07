"""Student Academic Record Discovery & Provenance Extraction.

Processes and structures official academic merit lists and examination notices for
Bengaluru City University (BCU) and Bangalore University (BU), maintaining explicit
university separation, evidence references, and validation statuses.
"""
from __future__ import annotations

import csv
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from lead_acquisition.models import AcademicRecord, utc_now_iso

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_V6_RECORDS = BASE_DIR / "output" / "undergraduate_v6" / "public_undergraduate_records.csv"
DEFAULT_WK_RECORDS = BASE_DIR / "output" / "undergraduate_v6" / "non_target_karnataka_university_records.csv"
DEFAULT_UNRESOLVED = BASE_DIR / "output" / "undergraduate_v6" / "unresolved_records.csv"


def extract_academic_records(out_path: Path) -> List[AcademicRecord]:
    """Load canonical source-backed records and structure them with explicit statuses."""
    records: List[AcademicRecord] = []

    # 1. Target pool records (BCU + BU)
    if DEFAULT_V6_RECORDS.exists():
        df_target = pd.read_csv(DEFAULT_V6_RECORDS)
        for _, row in df_target.iterrows():
            rec_id = str(row.get("record_id", ""))
            name = str(row.get("full_name", "")).strip()
            uni = str(row.get("qualifying_university", "")).strip()
            college = str(row.get("undergraduate_college_name", "")).strip() if pd.notna(row.get("undergraduate_college_name")) else ""
            prog = str(row.get("programme", "")).strip()
            level = str(row.get("programme_level", "Undergraduate")).strip()
            acad_year = str(row.get("source_admission_cycle", "2026-27")).strip()
            grad_year = str(row.get("graduation_year", "2026")).strip()
            src_url = str(row.get("academic_source_url", "")).strip()
            list_url = str(row.get("source_listing_url", "")).strip()
            doc_title = str(row.get("source_document_title", "")).strip()
            page_no = str(row.get("pdf_page_number", "")).strip()
            rank = str(row.get("source_rank", "")).strip()
            app_id = str(row.get("application_id", "")).strip() if pd.notna(row.get("application_id")) else ""
            evidence = str(row.get("academic_evidence", "")).strip()
            collision = str(row.get("identity_collision_status", "NO_REPEATED_NORMALIZED_NAME_IN_TARGET_POOL")).strip()
            notes = str(row.get("notes", "")).strip()

            status = "affiliation_confirmed;graduation_year_confirmed;source_extracted"
            if collision and "COLLISION" in collision:
                status += ";manual_review_required"

            records.append(AcademicRecord(
                record_id=rec_id,
                student_name=name,
                university=uni,
                college_name=college,
                programme=prog,
                programme_level=level,
                academic_year=acad_year,
                graduation_year=grad_year,
                status=status,
                source_document_type="Postgraduate Admission Omnibus Merit List",
                source_url=src_url,
                source_listing_url=list_url,
                source_document_title=doc_title,
                pdf_page_number=page_no,
                source_rank=rank,
                application_id=app_id,
                academic_evidence=evidence,
                identity_collision_status=collision,
                collected_at=utc_now_iso(),
                notes=notes or "Extracted from official university omnibus merit list. Personal contacts redacted per UGC privacy norms. Merit lists do not represent complete student rosters."
            ))

    # 2. Within Karnataka (WK) records - preserved separately with manual_review_required
    if DEFAULT_WK_RECORDS.exists():
        df_wk = pd.read_csv(DEFAULT_WK_RECORDS)
        for _, row in df_wk.iterrows():
            rec_id = str(row.get("record_id", ""))
            name = str(row.get("full_name", "")).strip()
            uni = "Within Karnataka (WK) - Affiliation Pending Review"
            prog = str(row.get("programme", "")).strip()
            src_url = str(row.get("academic_source_url", "")).strip()
            page_no = str(row.get("pdf_page_number", "")).strip()
            rank = str(row.get("source_rank", "")).strip()
            evidence = str(row.get("academic_evidence", "")).strip()

            records.append(AcademicRecord(
                record_id=rec_id,
                student_name=name,
                university=uni,
                college_name="",
                programme=prog,
                programme_level="Undergraduate",
                academic_year="2026-27",
                graduation_year="2026",
                status="manual_review_required;unresolved_university_affiliation",
                source_document_type="Postgraduate Admission Omnibus Merit List (WK Section)",
                source_url=src_url,
                source_listing_url="",
                source_document_title="BU Omnibus Merit List (Within Karnataka Section)",
                pdf_page_number=page_no,
                source_rank=rank,
                application_id="",
                academic_evidence=evidence,
                identity_collision_status="AFFILIATION_PENDING",
                collected_at=utc_now_iso(),
                notes="Candidate listed under Within Karnataka (WK) quota. University affiliation cannot be inferred from student name alone without institutional documentation."
            ))

    # Export to CSV
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow([
            "record_id", "student_name", "university", "college_name", "programme",
            "programme_level", "academic_year", "graduation_year", "status",
            "source_document_type", "source_url", "source_listing_url",
            "source_document_title", "pdf_page_number", "source_rank",
            "application_id", "academic_evidence", "identity_collision_status",
            "collected_at", "notes"
        ])
        for r in records:
            writer.writerow([
                r.record_id, r.student_name, r.university, r.college_name, r.programme,
                r.programme_level, r.academic_year, r.graduation_year, r.status,
                r.source_document_type, r.source_url, r.source_listing_url,
                r.source_document_title, r.pdf_page_number, r.source_rank,
                r.application_id, r.academic_evidence, r.identity_collision_status,
                r.collected_at, r.notes
            ])

    return records
