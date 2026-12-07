"""V10.6 Student Contact Acquisition & Verification Engine.

Manages:
1. Ingestion of the 540 baseline academic students.
2. Ingestion of voluntary student registrations from leads.db.
3. Verification-status-aware contact resolution.
4. Export of the primary deliverable: output/v10_6/student_contacts.csv (9 essential fields).
5. Generation of Section 5 contact metrics.
"""
from __future__ import annotations

import csv
from pathlib import Path
import re
import sqlite3
from typing import Any, Dict, List, Optional, Tuple

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "leads.db"


def normalize_name(name: str) -> str:
    clean = re.sub(r"\s+", " ", str(name or "")).strip().casefold()
    clean = re.sub(r"[.\"`|*]", " ", clean)
    return " ".join(clean.split())


def normalize_string(val: Any) -> str:
    val = "" if val is None else str(val)
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", val.casefold())).strip()


class ContactAcquisitionEngine:
    """Acquires, resolves, and verifies student contacts for the 540 academic baseline."""

    @classmethod
    def load_baseline_students(cls, path: Optional[Path] = None) -> List[Dict[str, Any]]:
        """Load the 540 unique individual students from the academic baseline."""
        target_path = path or (BASE_DIR / "output" / "v10_5" / "unique_student_candidates.csv")
        if not target_path.exists():
            target_path = BASE_DIR / "output" / "v10_4" / "unique_student_candidates.csv"

        with open(target_path, encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            return list(reader)

    @classmethod
    def load_registered_leads_from_db(cls) -> List[Dict[str, Any]]:
        """Load voluntary student opt-in leads from the SQLite database."""
        if not DB_PATH.exists():
            return []

        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        try:
            rows = conn.execute("""
                SELECT lead_id, full_name, university, college_name, course,
                       graduation_year, email, email_verification_status, mobile_number,
                       phone_verification_status, opt_out_status, source_type, created_at
                FROM leads
            """).fetchall()
            return [dict(r) for r in rows]
        except Exception:
            return []
        finally:
            conn.close()

    @classmethod
    def resolve_contacts_for_baseline(
        cls,
        baseline_students: List[Dict[str, Any]],
        registered_leads: List[Dict[str, Any]],
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """Resolve registered contacts against the baseline students.

        Returns:
            - contact_records: list of 540 dicts with the 9 essential fields
            - metrics: summary dictionary of Section 5 metrics
        """
        contact_records: List[Dict[str, Any]] = []

        # Index registered leads by (normalized_name, normalized_university)
        # Only consider active (non-opted-out) leads
        active_leads_map: Dict[Tuple[str, str], List[Dict[str, Any]]] = {}
        opted_out_count = 0
        rejected_or_ambiguous_count = 0

        for lead in registered_leads:
            if lead.get("opt_out_status") == "opted_out":
                opted_out_count += 1
                continue

            name_norm = normalize_name(lead.get("full_name", ""))
            uni_norm = normalize_string(lead.get("university", ""))

            # Filter out known dummy fixture domains
            email_val = str(lead.get("email", "")).strip().lower()
            if "example.com" in email_val or "sample.com" in email_val:
                rejected_or_ambiguous_count += 1
                continue

            # Check if this lead matches any student in the baseline
            key = (name_norm, "bu" if "bu" in uni_norm or "bangalore" in uni_norm else "bcu")
            if key not in active_leads_map:
                active_leads_map[key] = []
            active_leads_map[key].append(lead)

        # Track metrics
        total_students = len(baseline_students)
        voluntarily_registered_count = 0
        verified_email_count = 0
        verified_mobile_count = 0
        both_verified_count = 0
        awaiting_verification_count = 0

        # Match each baseline student
        matched_lead_ids = set()

        for student in baseline_students:
            s_name = student["full_name"]
            s_uni = student["university"]
            s_name_norm = normalize_name(s_name)
            s_uni_key = "bu" if "bu" in normalize_string(s_uni) or "bangalore" in normalize_string(s_uni) else "bcu"
            lookup_key = (s_name_norm, s_uni_key)

            candidate_leads = active_leads_map.get(lookup_key, [])

            # Filter candidates for best course / discipline alignment
            best_lead = None
            if candidate_leads:
                s_course = normalize_string(student.get("course_primary", ""))
                for lead in candidate_leads:
                    l_course = normalize_string(lead.get("course", ""))
                    # Exact or discipline match
                    if l_course == s_course or ("commerce" in s_course and "commerce" in l_course) or ("science" in s_course and "science" in l_course) or ("economics" in s_course and "economics" in l_course):
                        best_lead = lead
                        break
                # Strict association: Never use name-only or first-candidate fallback
                # If course / discipline does not align, do not associate with this candidate

            if best_lead:
                matched_lead_ids.add(best_lead["lead_id"])
                voluntarily_registered_count += 1

                # 1. Email Status Evaluation
                em_raw = str(best_lead.get("email", "")).strip()
                em_status_raw = best_lead.get("email_verification_status", "")
                if em_status_raw == "verified_token_confirmed":
                    final_email = em_raw
                    final_em_status = "VERIFIED_TOKEN_CONFIRMED"
                    verified_email_count += 1
                elif em_raw:
                    final_email = em_raw
                    final_em_status = "PENDING_EMAIL_VERIFICATION"
                    awaiting_verification_count += 1
                else:
                    final_email = ""
                    final_em_status = "NOT_PROVIDED"

                # 2. Mobile Status Evaluation
                ph_raw = str(best_lead.get("mobile_number", "")).strip()
                ph_status_raw = best_lead.get("phone_verification_status", "")
                if ph_status_raw == "verified_otp_confirmed":
                    final_mobile = ph_raw
                    final_ph_status = "VERIFIED_OTP_CONFIRMED"
                    verified_mobile_count += 1
                elif ph_raw:
                    final_mobile = ph_raw
                    final_ph_status = "PENDING_OTP_VERIFICATION"
                    awaiting_verification_count += 1
                else:
                    final_mobile = ""
                    final_ph_status = "NOT_PROVIDED"

                if final_em_status == "VERIFIED_TOKEN_CONFIRMED" and final_ph_status == "VERIFIED_OTP_CONFIRMED":
                    both_verified_count += 1

                # 3. College Name (if independently verified)
                # Keep blank unless verified by institutional authority
                college_verified = ""
                if best_lead.get("college_name_verified"):
                    college_verified = str(best_lead.get("college_name", "")).strip()

                contact_records.append({
                    "student_name": s_name,
                    "university": s_uni,
                    "college_name": college_verified,
                    "student_email": final_email,
                    "student_mobile": final_mobile,
                    "email_verification_status": final_em_status,
                    "mobile_verification_status": final_ph_status,
                    "contact_source": "DIRECT_STUDENT_OPT_IN_PORTAL",
                    "consent_status": "EXPLICIT_OPT_IN_GRANTED",
                })
            else:
                # Unregistered student from the baseline
                # Strict Rule: Blank contact field is preferable to incorrect/guessed contact!
                contact_records.append({
                    "student_name": s_name,
                    "university": s_uni,
                    "college_name": "",
                    "student_email": "",
                    "student_mobile": "",
                    "email_verification_status": "AWAITING_STUDENT_OPT_IN",
                    "mobile_verification_status": "AWAITING_STUDENT_OPT_IN",
                    "contact_source": "OFFICIAL_PUBLIC_ACADEMIC_RECORD",
                    "consent_status": "NO_DIRECT_CONSENT",
                })

        # Count registered leads that did not match any baseline student
        for key, leads_list in active_leads_map.items():
            for l in leads_list:
                if l["lead_id"] not in matched_lead_ids:
                    rejected_or_ambiguous_count += 1

        metrics = {
            "total_students_in_original_list": total_students,
            "students_who_voluntarily_registered": voluntarily_registered_count,
            "verified_email_addresses": verified_email_count,
            "verified_mobile_numbers": verified_mobile_count,
            "students_with_both_verified_email_and_mobile": both_verified_count,
            "contacts_awaiting_verification": awaiting_verification_count,
            "rejected_or_ambiguous_contact_submissions": rejected_or_ambiguous_count,
            "consent_withdrawals_opt_outs": opted_out_count,
        }

        return contact_records, metrics

    @classmethod
    def export_student_contacts_csv(
        cls,
        contact_records: List[Dict[str, Any]],
        output_path: Path,
    ) -> None:
        """Write the primary deliverable student_contacts.csv with the exact 9 fields."""
        output_path.parent.mkdir(parents=True, exist_ok=True)
        fieldnames = [
            "student_name",
            "university",
            "college_name",
            "student_email",
            "student_mobile",
            "email_verification_status",
            "mobile_verification_status",
            "contact_source",
            "consent_status",
        ]
        with open(output_path, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(contact_records)
