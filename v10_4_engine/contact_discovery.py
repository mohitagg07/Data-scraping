"""V10.4 Contact Discovery, Evaluation, and Forensics Engine.

Evaluates prospective candidate contact records against academic student identities
using the 8-attribute identity resolution engine and DPDPA 2023 compliance manager.
"""
from __future__ import annotations

from typing import Any

from v10_4_engine.consent_manager import ConsentManager
from v10_4_engine.contact_verification import ContactVerifier
from v10_4_engine.identity_resolver import IdentityResolver


class ContactDiscoveryEngine:
    """Evaluates prospective contact leads against the student baseline."""

    @classmethod
    def get_evaluated_candidate_contacts(cls) -> list[dict[str, Any]]:
        """Return the prospective candidate contact entities subject to forensic audit.

        Clarification: Exactly 2 candidate contact entities exist in the forensic audit queue:
        1. BCU Central College Administrative Switchboard (official university PBX).
        2. Kiran Kumar legacy test fixture (quarantined RFC 2606 sample).
        """
        return [
            {
                "candidate_source_id": "CAND-CONTACT-01",
                "full_name": "Registrar BCU",
                "student_name": "Registrar BCU",
                "email": "registrar@bcu.ac.in",
                "phone": "080-22131234",
                "university": "Bengaluru City University (BCU)",
                "college_name": "Central College Campus",
                "course": "University Administration",
                "graduation_year": "",
                "contact_source": "Official BCU University Contact Page (bcu.ac.in)",
                "provenance_source": "Official Public University Portal",
                "permission_reference": "None",
                "permission_basis": "PUBLIC_DIRECTORY",
                "has_authorized_consent": False,
                "consent_purpose": "institutional_administration",
                "entity_nature": "INSTITUTIONAL_ADMINISTRATIVE_SWITCHBOARD",
            },
            {
                "candidate_source_id": "CAND-CONTACT-02",
                "full_name": "Kiran Kumar",
                "student_name": "Kiran Kumar",
                "email": "kiran.kumar.sample@example.com",
                "phone": "9876500102",
                "university": "Bangalore University (BU)",
                "college_name": "",
                "course": "",
                "graduation_year": "2026",
                "contact_source": "Campus Career Fest Registration (Legacy Fixture)",
                "provenance_source": "Quarantined Fixture",
                "permission_reference": "EVENT-REG-2026-BU-12",
                "permission_basis": "QUARANTINED_FIXTURE_RFC2606",
                "has_authorized_consent": False,
                "consent_purpose": "campus_job_fair",
                "entity_nature": "QUARANTINED_DUMMY_SAMPLE_FIXTURE",
            },
        ]

    @classmethod
    def evaluate_contacts_against_students(
        cls,
        academic_records: list[dict[str, Any]],
        candidate_contacts: list[dict[str, Any]],
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
        """Perform exhaustive pairwise evaluation of candidate contacts against all academic records.

        Returns:
            - identity_audit_rows: 1,092 pairwise evaluations with all 8 component scores
            - rejected_matches: list of rejected comparisons
            - quarantined_matches: list of ambiguous or unconsented comparisons
            - enriched_student_records: 546 production student records
        """
        identity_audit_rows: list[dict[str, Any]] = []
        rejected_matches: list[dict[str, Any]] = []
        quarantined_matches: list[dict[str, Any]] = []

        # Map to track confirmed matches per student (student_record_id -> verified contact dict)
        verified_student_contacts: dict[str, dict[str, Any]] = {}

        for student in academic_records:
            s_id = student["student_record_id"]
            c_id = student.get("canonical_candidate_id", "")
            s_name = student["full_name"]
            s_uni = student["university"]

            for candidate in candidate_contacts:
                cand_src_id = candidate["candidate_source_id"]
                cand_name = candidate["full_name"]
                cand_contact = f"{candidate['email']} | {candidate['phone']}"

                # 1. 8-Attribute identity scoring
                total_score, score_breakdown, notes = IdentityResolver.calculate_identity_score(
                    student, candidate
                )

                # 2. Consent and authorization evaluation
                auth_result = ConsentManager.evaluate_contact_authorization(
                    email=candidate["email"],
                    phone=candidate["phone"],
                    contact_source=candidate["contact_source"],
                    permission_reference=candidate["permission_reference"],
                    permission_basis=candidate["permission_basis"],
                    intended_purpose="educational_course_marketing",
                )

                # 3. Match classification
                has_consent = auth_result["authorized"]
                classification, rationale = IdentityResolver.classify_match(
                    total_score=total_score,
                    score_breakdown=score_breakdown,
                    has_authorized_consent=has_consent,
                )

                # 4. Contact verification tiers
                verification = ContactVerifier.verify_contact_record(
                    email=candidate["email"],
                    phone=candidate["phone"],
                    source_url=candidate.get("provenance_source", ""),
                    identity_match_status=classification,
                    authorization_status=auth_result["status"],
                )

                audit_entry = {
                    "student_record_id": s_id,
                    "canonical_candidate_id": c_id,
                    "student_name": s_name,
                    "student_university": s_uni,
                    "candidate_source_id": cand_src_id,
                    "candidate_name": cand_name,
                    "candidate_contact": cand_contact,
                    "name_score": score_breakdown["name_score"],
                    "university_score": score_breakdown["university_score"],
                    "college_score": score_breakdown["college_score"],
                    "course_score": score_breakdown["course_score"],
                    "batch_score": score_breakdown["batch_score"],
                    "provenance_score": score_breakdown["provenance_score"],
                    "identifier_score": score_breakdown["identifier_score"],
                    "consent_score": score_breakdown["consent_score"],
                    "total_composite_score": total_score,
                    "match_classification": classification,
                    "match_rationale": rationale,
                    "authorization_status": auth_result["status"],
                    "verification_tier_status": verification["verification_status"],
                }
                identity_audit_rows.append(audit_entry)

                if classification == "VERIFIED_MATCH":
                    verified_student_contacts[s_id] = {
                        "email": candidate["email"],
                        "mobile_number": candidate["phone"],
                        "contact_source_url": candidate.get("provenance_source", ""),
                        "authorization_status": auth_result["status"],
                    }
                elif classification == "AMBIGUOUS_QUARANTINE":
                    quarantined_matches.append(audit_entry)
                else:
                    rejected_matches.append(audit_entry)

        # Build enriched student dataset (546 rows adhering strictly to the 16-column production schema)
        enriched_student_records: list[dict[str, Any]] = []
        for s in academic_records:
            s_id = s["student_record_id"]
            if s_id in verified_student_contacts:
                matched = verified_student_contacts[s_id]
                email_val = matched["email"]
                phone_val = matched["mobile_number"]
                email_url = matched["contact_source_url"]
                phone_url = matched["contact_source_url"]
                auth_val = matched["authorization_status"]
                verification_val = "VERIFIED_AUTHORIZED_STUDENT_CONTACT"
            else:
                email_val = ""
                phone_val = ""
                email_url = ""
                phone_url = ""
                auth_val = "UNAUTHORIZED_PUBLIC_ACADEMIC_RECORD"
                verification_val = "NO_AUTHORIZED_CONTACT_FOUND"

            enriched_row = {
                "student_record_id": s["student_record_id"],
                "canonical_candidate_id": s.get("canonical_candidate_id", ""),
                "full_name": s["full_name"],
                "university": s["university"],
                "college_name": s["college_name"],
                "course": s["course"],
                "graduation_year": s["graduation_year"],
                "graduation_year_status": s["graduation_year_status"],
                "email": email_val,
                "mobile_number": phone_val,
                "email_source_url": email_url,
                "phone_source_url": phone_url,
                "source_provenance_type": "OFFICIAL_PUBLIC_GAZETTE",
                "source_document": s["source_document"],
                "authorization_status": auth_val,
                "verification_status": verification_val,
            }
            enriched_student_records.append(enriched_row)

        return identity_audit_rows, rejected_matches, quarantined_matches, enriched_student_records
