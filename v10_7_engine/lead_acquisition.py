"""V10.7 Clean Student Lead Acquisition Engine.

Implements strict qualification and export rules for direct course marketing:
1. Exact 5 client-facing columns: name,email,mobile_number,college_name,passing_year.
2. Real email inbox verification (via actual configured SMTP provider, never mock or dev mode).
3. Real mobile phone ownership verification (via actual configured SMS gateway, never mock or dev mode).
4. Separate explicit marketing consent for both email and phone/messaging.
5. Strict exclusion of all test, audit, sample, demo, mock, dev, and opted-out records.
6. Absolute rejection of development-mode OTPs, static bypass tokens, or mock provider names.
7. College name and passing year preservation without guessing or synthetic imputation.
8. Internal distinction between student-reported information and institution-verified information.
9. Strict candidate association preventing name-only matching or first-candidate fallback.
10. Produces a clean header-only CSV when zero genuine eligible leads qualify.
"""
from __future__ import annotations

import csv
import logging
import os
from pathlib import Path
import re
import sqlite3
from typing import Any, Dict, List, Optional, Set, Tuple

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "leads.db"
COLLEGE_MASTER_PATH = BASE_DIR / "output" / "college_master.csv"
OUTPUT_DIR = BASE_DIR / "output" / "v10_7"
CLIENT_LEADS_CSV = OUTPUT_DIR / "client_leads.csv"

# Exact 5 columns requested for the final client deliverable
CLIENT_COLUMNS = ["name", "email", "mobile_number", "college_name", "passing_year"]

# Patterns to strictly exclude test / audit / synthetic data
EXCLUDED_CAMPAIGN_PATTERNS = re.compile(r"(test|audit|sample|demo|dev|mock|fixture|synthetic)", re.IGNORECASE)
EXCLUDED_EMAIL_PATTERNS = re.compile(r"(@example\.com|@sample\.com|test|audit|mock|dummy|synthetic)", re.IGNORECASE)
EXCLUDED_NAME_PATTERNS = re.compile(r"(test|audit|sample|demo|mock|candidate|synthetic)", re.IGNORECASE)

# Patterns that indicate a provider was simulated, mock, test, or unverified dev mode
MOCK_OR_DEV_PROVIDER_PATTERNS = re.compile(
    r"(mock|test|dummy|fake|sample|simulation|localhost|127\.0\.0\.1|none|dev|example|unverified)",
    re.IGNORECASE
)

# Static or dev OTP bypass patterns that must never qualify for production exports
DEV_OTP_PATTERNS = re.compile(r"^(000000|123456|999999|dev_.*|test_.*|mock_.*)$", re.IGNORECASE)


def get_db_connection(db_file: Optional[Path] = None) -> Optional[sqlite3.Connection]:
    target = db_file or DB_PATH
    if not target.exists():
        return None
    conn = sqlite3.connect(target)
    conn.row_factory = sqlite3.Row
    return conn


def load_official_colleges(college_file: Optional[Path] = None) -> Set[str]:
    """Load normalized official BCU and BU college names from college master."""
    target = college_file or COLLEGE_MASTER_PATH
    if not target.exists():
        return set()
    colleges: Set[str] = set()
    try:
        with open(target, encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for r in reader:
                cname = str(r.get("college_name", "")).strip().lower()
                if cname:
                    colleges.add(cname)
                    # Also add without punctuation
                    colleges.add(re.sub(r"[^a-z0-9 ]+", "", cname).strip())
    except Exception as e:
        logger.debug(f"Could not load official colleges: {e}")
    return colleges


class LeadAcquisitionEngineV10_7:
    """Acquires, validates, and exports genuine student course-marketing leads."""

    @classmethod
    def get_real_verification_records(cls, conn: sqlite3.Connection) -> Dict[str, Dict[str, Any]]:
        """Identify which leads have genuine, real external delivery verifications.

        A verification is REAL only if:
        1. Execution mode is 'configured_provider' (not 'development_mode_unverified').
        2. Delivery check succeeded ('verification_email_dispatched', 'otp_dispatched').
        3. Provider used is an actual production provider (NOT mock, dummy, test, localhost, or none).
        4. No failure or simulation recorded in audit logs.
        5. The token redeemed was not a static dev/test bypass OTP.
        """
        conn.row_factory = sqlite3.Row
        real_verifications: Dict[str, Dict[str, Any]] = {}

        # 1. Inspect verifications audit log
        try:
            cursor = conn.cursor()
            rows = cursor.execute("""
                SELECT lead_id, contact_type, provider_used, execution_mode, result_status, failure_reason
                FROM verifications
            """).fetchall()

            for r in rows:
                lid = r["lead_id"]
                ctype = r["contact_type"]
                provider = str(r["provider_used"] or "").strip()
                emode = str(r["execution_mode"] or "").strip()
                rstatus = str(r["result_status"] or "").strip()
                failure = str(r["failure_reason"] or "").strip()

                if lid not in real_verifications:
                    real_verifications[lid] = {
                        "email_real_dispatched": False,
                        "mobile_real_dispatched": False,
                        "email_provider": provider,
                        "mobile_provider": provider,
                    }

                # Reject any mock, dummy, dev, or simulated providers
                is_mock_provider = bool(MOCK_OR_DEV_PROVIDER_PATTERNS.search(provider))
                is_real_execution = (emode == "configured_provider") and not is_mock_provider
                delivery_succeeded = rstatus in ("verification_email_dispatched", "otp_dispatched") and not failure

                if is_real_execution and delivery_succeeded:
                    if ctype == "email":
                        real_verifications[lid]["email_real_dispatched"] = True
                        real_verifications[lid]["email_provider"] = provider
                    elif ctype == "mobile":
                        real_verifications[lid]["mobile_real_dispatched"] = True
                        real_verifications[lid]["mobile_provider"] = provider
        except Exception as e:
            logger.debug(f"Could not load verifications table: {e}")

        # 2. Cross-check verification_tokens table if present to detect dev-mode bypass tokens
        try:
            cursor = conn.cursor()
            token_rows = cursor.execute("""
                SELECT lead_id, contact_type, code_value, redeemed
                FROM verification_tokens
            """).fetchall()
            for tr in token_rows:
                lid = tr["lead_id"]
                ctype = tr["contact_type"]
                code_val = str(tr["code_value"] or "").strip()
                redeemed = int(tr["redeemed"] or 0)

                # If a static dev OTP was used, strictly revoke qualification
                if DEV_OTP_PATTERNS.match(code_val):
                    if lid in real_verifications:
                        if ctype == "mobile":
                            real_verifications[lid]["mobile_real_dispatched"] = False
                        elif ctype == "email":
                            real_verifications[lid]["email_real_dispatched"] = False
        except Exception:
            pass

        return real_verifications

    @classmethod
    def get_suppression_list(cls, conn: sqlite3.Connection) -> Set[str]:
        """Load all normalized identifiers in the opt_outs table."""
        suppressed: Set[str] = set()
        try:
            cursor = conn.cursor()
            rows = cursor.execute("SELECT identifier_normalized FROM opt_outs").fetchall()
            for r in rows:
                ident = str(r[0] or "").strip().lower()
                if ident:
                    suppressed.add(ident)
        except Exception as e:
            logger.debug(f"Could not load opt_outs table: {e}")
        return suppressed

    @classmethod
    def classify_college_provenance(cls, college_name: str, official_colleges: Optional[Set[str]] = None) -> str:
        """Internally distinguish student-reported college from institution-verified affiliation.

        Returns one of:
        - 'MISSING': If no college is provided (never guess!).
        - 'OFFICIAL_COLLEGE_AFFILIATION_MATCH': Matches an affiliated college from official college master.
        - 'STUDENT_SELF_REPORTED': Student voluntarily provided, but not independently verified in master.
        """
        raw = str(college_name or "").strip()
        if not raw or raw.lower() in ("unknown", "n/a", "none", "unspecified", "-", "null"):
            return "MISSING"

        if official_colleges is None:
            official_colleges = load_official_colleges()

        norm = raw.lower()
        norm_clean = re.sub(r"[^a-z0-9 ]+", "", norm).strip()

        if norm in official_colleges or norm_clean in official_colleges:
            return "OFFICIAL_COLLEGE_AFFILIATION_MATCH"
        for off in official_colleges:
            if off in norm or norm in off:
                return "OFFICIAL_COLLEGE_AFFILIATION_MATCH"

        return "STUDENT_SELF_REPORTED"

    @classmethod
    def classify_passing_year_provenance(cls, passing_year: str, gazette_year: Optional[str] = None) -> str:
        """Internally distinguish student-reported passing year from institution-verified passing year.

        Returns one of:
        - 'MISSING': If no passing year is provided (never guess!).
        - 'INSTITUTION_MERIT_GAZETTE_CONFIRMED': Verified against confirmed merit gazette baseline.
        - 'STUDENT_SELF_REPORTED': Voluntarily self-reported by the student upon registration.
        """
        raw = str(passing_year or "").strip()
        if not raw or not re.match(r"^\d{4}$", raw):
            return "MISSING"

        if gazette_year and str(gazette_year).strip() == raw:
            return "INSTITUTION_MERIT_GAZETTE_CONFIRMED"

        return "STUDENT_SELF_REPORTED"

    @classmethod
    def reconcile_registration_with_academic_record(
        cls,
        registration: Dict[str, Any],
        academic_candidates: List[Dict[str, Any]]
    ) -> Tuple[Optional[Dict[str, Any]], str]:
        """Ensure a registration CANNOT be attached to an unrelated academic record.

        STRICT RULES:
        1. Name-only matching is FORBIDDEN.
        2. First-candidate fallback is FORBIDDEN.
        3. Match requires: Full name match + University match + Course/Discipline match.
        4. If multiple candidates match name across different programs/colleges, REJECT ambiguity.
        """
        if not academic_candidates:
            return None, "NO_ACADEMIC_CANDIDATE_POOL"

        reg_name = str(registration.get("full_name") or registration.get("name") or "").strip().lower()
        reg_uni = str(registration.get("university") or "").strip().lower()
        reg_course = str(registration.get("course") or "").strip().lower()

        if not reg_name:
            return None, "MISSING_REGISTRATION_NAME"

        # Find candidates matching the student's name
        name_matches = [
            c for c in academic_candidates
            if str(c.get("full_name", "")).strip().lower() == reg_name
        ]

        if not name_matches:
            return None, "NO_NAME_MATCH"

        # Check university affiliation (BU vs BCU)
        reg_is_bu = "bu" in reg_uni or "bangalore" in reg_uni
        reg_is_bcu = "bcu" in reg_uni or "city" in reg_uni

        uni_matches = []
        for cand in name_matches:
            cand_uni = str(cand.get("university", "")).strip().lower()
            cand_is_bu = "bu" in cand_uni or "bangalore" in cand_uni
            cand_is_bcu = "bcu" in cand_uni or "city" in cand_uni
            if (reg_is_bu and cand_is_bu) or (reg_is_bcu and cand_is_bcu):
                uni_matches.append(cand)

        if not uni_matches:
            # University mismatch: Reject name-only association!
            return None, "REJECTED_UNIVERSITY_MISMATCH_NAME_ONLY"

        # Check course / discipline alignment
        course_matches = []
        for cand in uni_matches:
            cand_course = str(cand.get("course_primary") or cand.get("course") or "").strip().lower()
            # Exact course or shared discipline
            is_course_aligned = (
                (cand_course == reg_course) or
                ("commerce" in cand_course and "commerce" in reg_course) or
                ("science" in cand_course and "science" in reg_course) or
                ("economics" in cand_course and "economics" in reg_course) or
                ("management" in cand_course and "management" in reg_course)
            )
            if is_course_aligned:
                course_matches.append(cand)

        if not course_matches:
            # Course mismatch: Reject name-only association!
            return None, "REJECTED_COURSE_MISMATCH_NAME_ONLY"

        if len(course_matches) > 1:
            # Ambiguous multi-candidate collision: Strictly reject first-candidate fallback!
            return None, "REJECTED_AMBIGUOUS_MULTI_CANDIDATE_NO_FALLBACK"

        return course_matches[0], "CONFIRMED_HIGH_CONFIDENCE_RECONCILIATION"

    @classmethod
    def evaluate_lead_eligibility(
        cls,
        lead: Dict[str, Any],
        real_verifications: Dict[str, Dict[str, Any]],
        suppression_list: Set[str],
        strict_real_delivery: bool = True,
        require_verification: bool = True
    ) -> Tuple[bool, str]:
        """Evaluate whether a lead meets V10.7 eligibility criteria for direct course marketing.

        When require_verification is True: Requires actual two-channel OTP/token verification.
        When require_verification is False: Focuses on voluntary lead collection (5 valid fields + consent).
        Returns (is_eligible, reason_or_status).
        """
        lead_id = lead.get("lead_id", "")
        name = str(lead.get("full_name") or lead.get("name") or "").strip()
        email = str(lead.get("email", "")).strip().lower()
        mobile = str(lead.get("mobile_number", "")).strip()
        college = str(lead.get("college_name", "")).strip()
        passing_year = str(lead.get("graduation_year") or lead.get("passing_year") or "").strip()
        campaign = str(lead.get("campaign_id", "")).strip()
        opt_out = str(lead.get("opt_out_status", "")).strip().lower()
        em_status = str(lead.get("email_verification_status", "")).strip().lower()
        ph_status = str(lead.get("phone_verification_status", "")).strip().lower()
        em_consent = str(lead.get("email_consent", "")).strip().lower()
        ph_consent = str(lead.get("phone_or_messaging_consent", "")).strip().lower()

        # 1. Opt-out and suppression check
        if opt_out in ("opted_out", "erased_deleted"):
            return False, "EXCLUDED_OPTED_OUT"
        clean_mobile_digits = re.sub(r"\D+", "", mobile)
        if email in suppression_list or mobile in suppression_list or clean_mobile_digits in suppression_list:
            return False, "EXCLUDED_SUPPRESSED_IDENTIFIER"

        # 2. Exclude test, audit, sample, demo, mock campaigns and synthetic data
        if EXCLUDED_CAMPAIGN_PATTERNS.search(campaign):
            return False, "EXCLUDED_TEST_AUDIT_CAMPAIGN"
        if EXCLUDED_EMAIL_PATTERNS.search(email):
            return False, "EXCLUDED_TEST_EMAIL"
        if EXCLUDED_NAME_PATTERNS.search(name):
            return False, "EXCLUDED_TEST_NAME"

        # 3. Required contact fields must be present and valid
        if not name or len(name) < 2:
            return False, "MISSING_NAME"
        if not email or "@" not in email:
            return False, "MISSING_OR_INVALID_EMAIL"
        if not mobile or len(clean_mobile_digits) < 10:
            return False, "MISSING_OR_INVALID_MOBILE"

        # 4. College Name and Passing Year must be supplied directly (NEVER guess missing information!)
        college_prov = cls.classify_college_provenance(college)
        if college_prov == "MISSING":
            return False, "MISSING_COLLEGE_NAME"

        year_prov = cls.classify_passing_year_provenance(passing_year)
        if year_prov == "MISSING":
            return False, "MISSING_OR_INVALID_PASSING_YEAR"

        # 5. Separate marketing consent check: Both email and phone consent must be recorded
        if em_consent not in ("granted", "true", "1"):
            return False, "NO_EMAIL_CONSENT"
        if ph_consent not in ("granted", "true", "1"):
            return False, "NO_PHONE_CONSENT"

        # 6. Contact Verification Status check (only if require_verification is True)
        if require_verification:
            if em_status != "verified_token_confirmed":
                return False, "EMAIL_NOT_VERIFIED"
            if ph_status != "verified_otp_confirmed":
                return False, "MOBILE_NOT_VERIFIED"

            # 7. Real provider delivery check: Never count simulated delivery or mock providers as real
            if strict_real_delivery:
                vinfo = real_verifications.get(lead_id, {})
                if not vinfo.get("email_real_dispatched", False):
                    return False, "EMAIL_NOT_DELIVERED_VIA_REAL_SMTP"
                if not vinfo.get("mobile_real_dispatched", False):
                    return False, "MOBILE_NOT_DELIVERED_VIA_REAL_SMS"

        return True, "ELIGIBLE_GENUINE_LEAD"

    @classmethod
    def acquire_and_export_leads(
        cls,
        output_path: Optional[Path] = None,
        db_file: Optional[Path] = None,
        strict_real_delivery: bool = True,
        require_verification: Optional[bool] = None
    ) -> Dict[str, Any]:
        """Acquire eligible leads from the database and export to client_leads.csv.

        Produces an empty CSV with the 5 required headers if 0 eligible leads exist.
        """
        dest_path = output_path or CLIENT_LEADS_CSV
        dest_path.parent.mkdir(parents=True, exist_ok=True)

        conn = get_db_connection(db_file)
        if not conn:
            cls.write_client_csv([], dest_path)
            return {
                "total_db_leads": 0,
                "real_sms_dispatch_count": 0,
                "real_email_dispatch_count": 0,
                "successfully_verified_mobile_count": 0,
                "successfully_verified_email_count": 0,
                "both_channel_verified_leads_count": 0,
                "eligible_client_leads": 0,
                "excluded_test_or_unverified": 0,
                "output_file": str(dest_path),
            }

        try:
            cursor = conn.cursor()
            rows = cursor.execute("SELECT * FROM leads ORDER BY created_at ASC").fetchall()
            leads = [dict(r) for r in rows]
            real_verifications = cls.get_real_verification_records(conn)
            suppression_list = cls.get_suppression_list(conn)
        finally:
            conn.close()

        if require_verification is None:
            require_verification = os.environ.get("REQUIRE_LEAD_VERIFICATION", "1" if strict_real_delivery else "0") == "1"

        # Count real metrics across all database records
        real_sms_dispatches = sum(1 for v in real_verifications.values() if v.get("mobile_real_dispatched"))
        real_email_dispatches = sum(1 for v in real_verifications.values() if v.get("email_real_dispatched"))

        # Successfully verified contacts must have been verified via real delivery
        verified_mobiles = 0
        verified_emails = 0
        both_channel_verified = 0

        eligible_records: List[Dict[str, str]] = []
        excluded_count = 0

        for lead in leads:
            lid = lead.get("lead_id", "")
            vinfo = real_verifications.get(lid, {})

            has_real_em_verif = (
                lead.get("email_verification_status") == "verified_token_confirmed" and
                vinfo.get("email_real_dispatched", False)
            )
            has_real_ph_verif = (
                lead.get("phone_verification_status") == "verified_otp_confirmed" and
                vinfo.get("mobile_real_dispatched", False)
            )

            if has_real_ph_verif:
                verified_mobiles += 1
            if has_real_em_verif:
                verified_emails += 1
            if has_real_ph_verif and has_real_em_verif:
                both_channel_verified += 1

            is_ok, reason = cls.evaluate_lead_eligibility(
                lead,
                real_verifications=real_verifications,
                suppression_list=suppression_list,
                strict_real_delivery=strict_real_delivery,
                require_verification=require_verification
            )

            if is_ok:
                clean_phone = re.sub(r"\D+", "", lead.get("mobile_number", ""))
                if len(clean_phone) == 12 and clean_phone.startswith("91"):
                    clean_phone = clean_phone[2:]
                elif len(clean_phone) == 11 and clean_phone.startswith("0"):
                    clean_phone = clean_phone[1:]

                eligible_records.append({
                    "name": str(lead.get("full_name") or lead.get("name") or "").strip(),
                    "email": str(lead.get("email", "")).strip().lower(),
                    "mobile_number": clean_phone,
                    "college_name": str(lead.get("college_name", "")).strip(),
                    "passing_year": str(lead.get("graduation_year") or lead.get("passing_year") or "").strip(),
                })
            else:
                excluded_count += 1

        cls.write_client_csv(eligible_records, dest_path)

        return {
            "total_db_leads": len(leads),
            "real_sms_dispatch_count": real_sms_dispatches,
            "real_email_dispatch_count": real_email_dispatches,
            "successfully_verified_mobile_count": verified_mobiles,
            "successfully_verified_email_count": verified_emails,
            "both_channel_verified_leads_count": both_channel_verified,
            "eligible_client_leads": len(eligible_records),
            "excluded_test_or_unverified": excluded_count,
            "output_file": str(dest_path),
        }

    @classmethod
    def write_client_csv(cls, records: List[Dict[str, str]], output_path: Path) -> None:
        """Write client CSV with only the exact 5 columns in exact order."""
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=CLIENT_COLUMNS)
            writer.writeheader()
            if records:
                writer.writerows(records)
