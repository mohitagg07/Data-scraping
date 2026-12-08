"""V10.7 Multi-Source Bulk Lead Acquisition Pipeline.

Supports bulk student lead ingestion from multiple authorized sources:
1. Permitted input files in inputs/ (CSV, Excel .xlsx, SQLite .db)
2. Authorized institutional / TPO partner exports
3. Voluntary student opt-in registrations from data/leads.db
4. Client-provided authorized contact lists

Applies strict data normalization, 5-field completeness validation,
de-duplication, and source authorization checks.

Generates:
- output/v10_7/client_leads.csv (Strictly 5 columns: name,email,mobile_number,college_name,passing_year)
- output/v10_7/lead_provenance.csv (Full internal audit tracking)
- output/v10_7/incomplete_records.csv
- output/v10_7/duplicate_records.csv
- output/v10_7/quarantined_records.csv
- output/v10_7/rejected_records.csv
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import csv
import glob
import io
import json
import logging
import os
from pathlib import Path
import re
import sqlite3
from typing import Any, Dict, List, Optional, Set, Tuple

import pandas as pd

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
INPUTS_DIR = BASE_DIR / "inputs"
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output" / "v10_7"
COLLEGE_MASTER_PATH = BASE_DIR / "output" / "college_master.csv"

# Exact 5 client-required columns
CLIENT_COLUMNS = ["name", "email", "mobile_number", "college_name", "passing_year"]

# Purpose named in the V10.7 student registration consent notice.
TARGET_MARKETING_PURPOSE = (
    "Educational course counseling, skill development masterclasses, and certified career updates."
)
GRANTED_VALUES = {"granted", "true", "1"}

# Synthetic / test exclusion patterns
TEST_PATTERNS = re.compile(r"(test|audit|sample|mock|dummy|synthetic|candidate)", re.IGNORECASE)
TEST_EMAILS = re.compile(r"(@example\.com|@sample\.com|test|mock|dummy)", re.IGNORECASE)
FAKE_PHONES = re.compile(r"^(0000000000|1111111111|1234567890|9999999999|9876543210)$")

# Standard RFC 5322 regex for email validation
EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)+$")

# Suspicious typo domains that fail delivery
SUSPICIOUS_DOMAINS = {
    "gamil.com", "gmai.com", "gmial.com", "gmil.com", "gmaill.com", "gmal.com",
    "yaho.com", "yahooo.com", "outlok.com", "hotmial.com", "redifmail.com", "rediffmial.com"
}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def normalize_text(val: Any) -> str:
    if val is None or pd.isna(val):
        return ""
    s = str(val).strip()
    s = re.sub(r"\s+", " ", s)
    return s


def normalize_email(val: Any) -> Tuple[str, bool, str]:
    """Normalize email and validate format.
    Returns (normalized_email, is_valid, quality_note).
    """
    if val is None or pd.isna(val):
        return "", False, "MISSING_EMAIL"
    raw = str(val).strip().lower()
    if not raw:
        return "", False, "MISSING_EMAIL"
    if not EMAIL_REGEX.match(raw):
        return raw, False, "INVALID_EMAIL_SYNTAX"
    domain = raw.split("@")[-1]
    if domain in SUSPICIOUS_DOMAINS:
        return raw, False, f"SUSPICIOUS_TYPO_DOMAIN ({domain})"
    return raw, True, "VALID_SYNTAX"


def normalize_mobile(val: Any) -> Tuple[str, bool, str]:
    """Normalize Indian mobile number and check 10-digit format.
    Returns (normalized_phone, is_valid, quality_note).
    """
    if val is None or pd.isna(val):
        return "", False, "MISSING_MOBILE"
    raw = str(val).strip()
    if raw.endswith(".0"):
        raw = raw[:-2]
    digits = re.sub(r"\D+", "", raw)
    if not digits:
        return "", False, "MISSING_MOBILE"
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    
    if len(digits) != 10:
        return digits, False, f"INVALID_PHONE_LENGTH ({len(digits)}_DIGITS)"
    if digits[0] not in "6789":
        return digits, False, f"INVALID_INDIAN_MOBILE_START_DIGIT ({digits[0]})"
    if FAKE_PHONES.match(digits):
        return digits, False, "REJECTED_TEST_OR_DUMMY_MOBILE"
    return digits, True, "VALID_10_DIGIT_MOBILE"


def normalize_passing_year(val: Any) -> Tuple[str, bool, str]:
    """Normalize passing year. Must be explicitly documented 4-digit year.
    Returns (year, is_valid, quality_note).
    """
    if val is None or pd.isna(val):
        return "", False, "MISSING_PASSING_YEAR"
    raw = str(val).strip()
    # If float string like '2026.0'
    if raw.endswith(".0"):
        raw = raw[:-2]
    if not raw:
        return "", False, "MISSING_PASSING_YEAR"
    match = re.search(r"\b(20[1-3][0-9])\b", raw)
    if match:
        year_str = match.group(1)
        return year_str, True, "VALID_PASSING_YEAR"
    return "", False, f"UNRECOGNIZED_PASSING_YEAR ({raw})"


def load_official_colleges(col_path: Optional[Path] = None) -> Set[str]:
    target = col_path or COLLEGE_MASTER_PATH
    if not target.exists():
        return set()
    colleges: Set[str] = set()
    try:
        df = pd.read_csv(target)
        for c in df["college_name"].dropna().unique():
            cn = str(c).strip().lower()
            if cn:
                colleges.add(cn)
                colleges.add(re.sub(r"[^a-z0-9 ]+", "", cn).strip())
    except Exception:
        pass
    return colleges


class MultiSourceLeadPipeline:
    """End-to-end multi-source bulk student lead acquisition and processing engine."""

    # Common column alias mappings
    COLUMN_ALIASES = {
        "name": ["student_name", "full_name", "candidate_name", "name", "student name", "student"],
        "email": ["email", "student_email", "email_id", "email_address", "student email id", "mail"],
        "mobile_number": ["mobile_number", "mobile", "phone_number", "phone", "contact_no", "contact_number", "whatsapp_number"],
        "college_name": ["college_name", "college", "institution", "institution_name", "undergraduate_college_name", "college name"],
        "passing_year": ["passing_year", "graduation_year", "batch_year", "year_of_completion", "passing year", "year"],
        "university": ["university", "university_affiliation", "board", "institution_parent"],
        "permission_basis": ["permission_basis", "consent_basis", "permission_type", "authorization_type"],
        "permission_reference": ["permission_reference", "mou_reference", "contract_reference", "consent_reference", "opt_in_id"],
        "email_consent": ["email_consent", "email_marketing_consent"],
        "phone_or_messaging_consent": ["phone_or_messaging_consent", "phone_consent", "sms_consent"],
        "email_verification_status": ["email_verification_status"],
        "phone_verification_status": ["phone_verification_status"],
        "purpose": ["purpose", "consent_purpose", "allowed_purpose"],
        "consent_timestamp": ["consent_timestamp"],
        "consent_text_version": ["consent_text_version"],
        "opt_out_status": ["opt_out_status"]
    }

    def __init__(
        self,
        inputs_dir: Optional[Path] = None,
        output_dir: Optional[Path] = None,
        db_path: Optional[Path] = None,
        college_master: Optional[Path] = None
    ) -> None:
        self.inputs_dir = Path(inputs_dir) if inputs_dir else INPUTS_DIR
        self.output_dir = Path(output_dir) if output_dir else OUTPUT_DIR
        self.db_path = Path(db_path) if db_path else DATA_DIR / "leads.db"
        self.official_colleges = load_official_colleges(college_master)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Output file paths
        self.client_leads_csv = self.output_dir / "client_leads.csv"
        self.lead_provenance_csv = self.output_dir / "lead_provenance.csv"
        self.incomplete_records_csv = self.output_dir / "incomplete_records.csv"
        self.duplicate_records_csv = self.output_dir / "duplicate_records.csv"
        self.quarantined_records_csv = self.output_dir / "quarantined_records.csv"
        self.rejected_records_csv = self.output_dir / "rejected_records.csv"

    def _load_suppression_list(self) -> Set[str]:
        """Read normalized opt-out identifiers from the registration database."""
        suppressed: Set[str] = set()
        if not self.db_path.exists():
            return suppressed
        conn = None
        try:
            conn = sqlite3.connect(self.db_path)
            table = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='opt_outs'"
            ).fetchone()
            if table:
                rows = conn.execute(
                    "SELECT identifier_normalized FROM opt_outs"
                ).fetchall()
                suppressed = {
                    normalize_text(row[0]).casefold()
                    for row in rows
                    if normalize_text(row[0])
                }
        except sqlite3.Error as exc:
            logger.warning("Could not load opt-out registry: %s", exc)
        finally:
            if conn is not None:
                conn.close()
        return suppressed

    @staticmethod
    def _is_contact_suppressed(email: str, mobile: str, suppression_list: Set[str]) -> bool:
        email_key = normalize_text(email).casefold()
        mobile_digits = re.sub(r"\D+", "", normalize_text(mobile))
        candidates = {email_key, normalize_text(mobile).casefold(), mobile_digits}
        if len(mobile_digits) == 10:
            candidates.update({f"91{mobile_digits}", f"+91{mobile_digits}"})
        elif len(mobile_digits) == 12 and mobile_digits.startswith("91"):
            candidates.update({mobile_digits[2:], f"+{mobile_digits}"})
        return any(candidate and candidate in suppression_list for candidate in candidates)

    def map_columns(self, df_cols: List[str]) -> Dict[str, str]:
        """Map raw columns to standardized field names using aliases."""
        mapping: Dict[str, str] = {}
        clean_key = lambda s: re.sub(r"[\s_-]+", "", str(s).strip().lower())
        cols_norm = {clean_key(c): c for c in df_cols}
        
        for standard_field, aliases in self.COLUMN_ALIASES.items():
            for alias in aliases:
                norm_alias = clean_key(alias)
                if norm_alias in cols_norm:
                    mapping[standard_field] = cols_norm[norm_alias]
                    break
        return mapping

    def load_source_manifest(self) -> Dict[str, Dict[str, Any]]:
        """Load optional source permissions manifest from inputs/source_manifest.json."""
        manifest_file = self.inputs_dir / "source_manifest.json"
        if not manifest_file.exists():
            manifest_file = self.inputs_dir / "source_permissions.json"
        if manifest_file.exists():
            try:
                with open(manifest_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"Could not parse manifest {manifest_file}: {e}")
        return {}

    def discover_input_sources(self) -> List[Dict[str, Any]]:
        """Discover all available input sources across inputs/ and database."""
        sources: List[Dict[str, Any]] = []
        manifest = self.load_source_manifest()

        # 1. Check all files in inputs/
        if self.inputs_dir.exists():
            for fp in sorted(self.inputs_dir.iterdir()):
                if fp.is_file():
                    fname = fp.name
                    suffix = fp.suffix.lower()
                    if suffix in [".csv", ".xlsx", ".xls", ".db"] and not fname.startswith("."):
                        meta = manifest.get(fname, {})
                        source_type = meta.get("source_type") or self._infer_source_type(fname)
                        perm_ref = normalize_text(meta.get("permission_reference"))
                        allowed_purpose = normalize_text(meta.get("allowed_purpose"))
                        # A filename or arbitrary row reference is not proof of authorization.
                        # Require an explicit manifest decision, evidence reference, target purpose,
                        # student-consent confirmation, and contact verification assertion.
                        manifest_authorized = (
                            meta.get("is_authorized") is True
                            and bool(perm_ref)
                            and allowed_purpose.casefold() == TARGET_MARKETING_PURPOSE.casefold()
                            and meta.get("student_consent_confirmed") is True
                            and meta.get("contacts_verified") is True
                        )
                        sources.append({
                            "source_name": fname,
                            "source_type": source_type,
                            "file_path": fp,
                            "file_type": suffix[1:],
                            "permission_reference": perm_ref,
                            "allowed_purpose": allowed_purpose,
                            "authorized_sheets": meta.get("authorized_sheets", []),
                            "is_authorized": manifest_authorized
                        })

        # 2. Check voluntary registration database (data/leads.db)
        if self.db_path.exists():
            sources.append({
                "source_name": "data/leads.db:leads",
                "source_type": "voluntary_student_opt_in",
                "file_path": self.db_path,
                "file_type": "sqlite",
                "permission_reference": "",
                "allowed_purpose": TARGET_MARKETING_PURPOSE,
                "authorization_mode": "ROW_LEVEL_VERIFIED_OPT_IN",
                "is_authorized": False
            })

        return sources

    def _infer_source_type(self, filename: str) -> str:
        fn = filename.lower()
        if "tpo" in fn or "placement" in fn or "college_partner" in fn:
            return "institution_tpo_partnership"
        if "client" in fn or "authorized" in fn:
            return "client_authorized_dataset"
        if "licensed" in fn or "partner" in fn:
            return "licensed_provider_api"
        if "sample" in fn:
            return "unverified_sample_dataset"
        if "without_contact" in fn or "without contact" in fn:
            return "public_academic_registry"
        return "external_import_dataset"

    def _direct_opt_in_is_authorized(self, record: Dict[str, Any]) -> bool:
        """Require purpose-specific, two-channel consent and completed ownership checks."""
        email_consent = normalize_text(record.get("email_consent")).casefold()
        phone_consent = normalize_text(record.get("phone_or_messaging_consent")).casefold()
        email_status = normalize_text(record.get("email_verification_status")).casefold()
        phone_status = normalize_text(record.get("phone_verification_status")).casefold()
        purpose = normalize_text(record.get("purpose")).casefold()
        consent_timestamp = normalize_text(record.get("consent_timestamp"))
        consent_version = normalize_text(record.get("consent_text_version"))
        return (
            email_consent in GRANTED_VALUES
            and phone_consent in GRANTED_VALUES
            and email_status == "verified_token_confirmed"
            and phone_status == "verified_otp_confirmed"
            and purpose == TARGET_MARKETING_PURPOSE.casefold()
            and bool(consent_timestamp)
            and bool(consent_version)
            and bool((record.get("_real_verification") or {}).get("email_real_dispatched"))
            and bool((record.get("_real_verification") or {}).get("mobile_real_dispatched"))
        )

    def read_records_from_source(self, source: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Read and map raw records from a discovered source file."""
        fp = Path(source["file_path"])
        ftype = source["file_type"]
        raw_records: List[Dict[str, Any]] = []

        try:
            if ftype == "csv":
                df = pd.read_csv(fp, low_memory=False)
                raw_records = self._df_to_raw_records(df, source)
            elif ftype in ("xlsx", "xls"):
                # Read every worksheet. A workbook is not a single-sheet data source.
                workbook = pd.read_excel(fp, sheet_name=None)
                for sheet_name, sheet_df in workbook.items():
                    if sheet_df.empty and len(sheet_df.columns) == 0:
                        continue
                    has_header = any(
                        "name" in str(col).lower() or "college" in str(col).lower()
                        for col in sheet_df.columns
                    )
                    if not has_header:
                        sheet_df = pd.read_excel(fp, sheet_name=sheet_name, header=None)
                    # For multi-sheet workbooks, only specifically approved sheets inherit
                    # the manifest's authorization. Unlisted sheets remain untrusted.
                    sheet_source = {
                        **source,
                        "sheet_name": sheet_name,
                        "is_authorized": bool(
                            source.get("is_authorized")
                            and sheet_name in (source.get("authorized_sheets") or [])
                        )
                    }
                    raw_records.extend(self._df_to_raw_records(sheet_df, sheet_source))
            elif ftype == "sqlite":
                conn = sqlite3.connect(fp)
                conn.row_factory = sqlite3.Row
                rows = conn.execute("SELECT * FROM leads ORDER BY created_at ASC").fetchall()
                # Reuse the strict provider-audit verifier; DB status fields alone are not enough.
                from v10_7_engine.lead_acquisition import LeadAcquisitionEngineV10_7
                real_verifications = LeadAcquisitionEngineV10_7.get_real_verification_records(conn)
                for r in rows:
                    record = dict(r)
                    record["_real_verification"] = real_verifications.get(
                        str(record.get("lead_id") or ""), {}
                    )
                    raw_records.append(record)
                conn.close()
        except Exception as e:
            logger.error(f"Error reading source {fp}: {e}")

        return raw_records

    def _df_to_raw_records(self, df: pd.DataFrame, source: Dict[str, Any]) -> List[Dict[str, Any]]:
        # Handle headerless 5-column sample files
        if any("Unnamed" in str(c) or isinstance(c, int) for c in df.columns):
            if len(df.columns) == 5:
                df = df.rename(columns={
                    df.columns[0]: "college_name",
                    df.columns[1]: "student_name",
                    df.columns[2]: "mobile_number",
                    df.columns[3]: "email",
                    df.columns[4]: "programme"
                })
        
        mapping = self.map_columns(df.columns.tolist())
        records = []
        for idx, row in df.iterrows():
            perm_val = (
                row.get(mapping.get("permission_reference")) or
                row.get(mapping.get("permission_basis")) or
                source.get("permission_reference", "")
            )
            rec = {
                "raw_name": row.get(mapping.get("name")),
                "raw_email": row.get(mapping.get("email")),
                "raw_mobile": row.get(mapping.get("mobile_number")),
                "raw_college": row.get(mapping.get("college_name")),
                "raw_passing_year": row.get(mapping.get("passing_year")),
                "raw_university": row.get(mapping.get("university")),
                "permission_basis": perm_val,
                "source_row_index": idx + 1,
                "source_sheet_name": source.get("sheet_name", ""),
                "source_is_authorized": bool(source.get("is_authorized", False)),
                "email_consent": row.get(mapping.get("email_consent")),
                "phone_or_messaging_consent": row.get(mapping.get("phone_or_messaging_consent")),
                "email_verification_status": row.get(mapping.get("email_verification_status")),
                "phone_verification_status": row.get(mapping.get("phone_verification_status")),
                "purpose": row.get(mapping.get("purpose")),
                "consent_timestamp": row.get(mapping.get("consent_timestamp")),
                "consent_text_version": row.get(mapping.get("consent_text_version")),
                "opt_out_status": row.get(mapping.get("opt_out_status"))
            }
            records.append(rec)
        return records

    def process_all_sources(
        self,
        additional_sources: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """Execute the bulk pipeline across all sources.
        
        Classifies records into:
        - Eligible Client Leads (output/v10_7/client_leads.csv)
        - Incomplete Records (output/v10_7/incomplete_records.csv)
        - Duplicate Records (output/v10_7/duplicate_records.csv)
        - Quarantined Records (output/v10_7/quarantined_records.csv)
        - Rejected Records (output/v10_7/rejected_records.csv)
        - Full Provenance Tracking (output/v10_7/lead_provenance.csv)
        """
        sources = self.discover_input_sources()
        if additional_sources:
            sources.extend(additional_sources)
        suppression_list = self._load_suppression_list()

        # Tracking registries
        seen_contacts: Dict[str, str] = {} # contact_key -> lead_id
        seen_names_colleges: Set[Tuple[str, str]] = set()

        # Load previously exported leads to maintain incremental idempotence
        previously_delivered_leads: List[Dict[str, str]] = []
        if self.client_leads_csv.exists():
            try:
                df_prev = pd.read_csv(self.client_leads_csv)
                if list(df_prev.columns) == CLIENT_COLUMNS:
                    for _, r in df_prev.iterrows():
                        em = str(r.get("email", "")).strip().lower()
                        mob = str(r.get("mobile_number", "")).strip()
                        if self._is_contact_suppressed(em, mob, suppression_list):
                            continue
                        if em:
                            seen_contacts[f"em:{em}"] = "PREVIOUSLY_DELIVERED"
                        if mob:
                            seen_contacts[f"ph:{mob}"] = "PREVIOUSLY_DELIVERED"
                        previously_delivered_leads.append(r.to_dict())
            except Exception:
                pass

        eligible_leads: List[Dict[str, str]] = list(previously_delivered_leads)
        provenance_records: List[Dict[str, str]] = []
        incomplete_records: List[Dict[str, Any]] = []
        duplicate_records: List[Dict[str, Any]] = []
        quarantined_records: List[Dict[str, Any]] = []
        rejected_records: List[Dict[str, Any]] = []

        total_scanned = 0
        source_summary: List[Dict[str, Any]] = []

        lead_counter = len(previously_delivered_leads) + 1

        for src in sources:
            src_name = src["source_name"]
            src_type = src["source_type"]
            src_perm = src.get("permission_reference", "")
            is_authorized = src.get("is_authorized", False)
            
            records = self.read_records_from_source(src)
            src_total = len(records)
            src_eligible = 0
            src_incomplete = 0
            src_quarantined = 0
            src_duplicate = 0
            src_rejected = 0

            for rec in records:
                total_scanned += 1
                lead_id = f"LEAD-V107-{lead_counter:06d}"
                lead_counter += 1

                # Normalize 5 core fields
                raw_n = rec.get("raw_name") or rec.get("full_name") or rec.get("name")
                raw_e = rec.get("raw_email") or rec.get("email")
                raw_m = rec.get("raw_mobile") or rec.get("mobile_number")
                raw_c = rec.get("raw_college") or rec.get("college_name")
                raw_y = rec.get("raw_passing_year") or rec.get("graduation_year") or rec.get("passing_year")

                name = normalize_text(raw_n)
                email, email_valid, email_note = normalize_email(raw_e)
                mobile, mobile_valid, mobile_note = normalize_mobile(raw_m)
                college = normalize_text(raw_c)
                passing_year, year_valid, year_note = normalize_passing_year(raw_y)

                # Opt out / suppression / test pattern check
                opt_out = str(rec.get("opt_out_status", "")).strip().lower() in {
                    "opted_out", "erased_deleted", "suppressed", "deleted"
                }
                contact_suppressed = self._is_contact_suppressed(email, mobile, suppression_list)
                is_test_record = bool(
                    TEST_PATTERNS.search(name) or
                    TEST_EMAILS.search(email) or
                    TEST_PATTERNS.search(str(rec.get("campaign_id", "")))
                )

                # Check missing fields
                missing_fields = []
                if not name: missing_fields.append("name")
                if not email: missing_fields.append("email")
                if not mobile: missing_fields.append("mobile_number")
                if not college: missing_fields.append("college_name")
                if not passing_year: missing_fields.append("passing_year")

                # Authorization must come from an approved manifest or a verified direct opt-in.
                # A non-empty permission_basis/reference inside an arbitrary file is not enough.
                source_sheet_name = normalize_text(rec.get("source_sheet_name"))
                record_source_name = (
                    f"{src_name}::{source_sheet_name}" if source_sheet_name else src_name
                )
                row_perm = normalize_text(src_perm)
                if src_type == "voluntary_student_opt_in":
                    is_row_authorized = self._direct_opt_in_is_authorized(rec)
                    if is_row_authorized:
                        row_perm = normalize_text(rec.get("consent_text_version")) or "VERIFIED_STUDENT_OPT_IN"
                else:
                    is_row_authorized = bool(rec.get("source_is_authorized", is_authorized))

                # Build base provenance row
                prov_entry = {
                    "lead_id": lead_id,
                    "source_name": record_source_name,
                    "source_type": src_type,
                    "source_url_or_file": str(src.get("file_path", src_name)),
                    "collected_at": utc_now_iso(),
                    "permission_or_authorization_reference": row_perm,
                    "contact_source_status": "AUTHORIZED" if is_row_authorized else "UNVERIFIED_AUTHORIZATION",
                    "quality_status": "COMPLETE_5_FIELDS" if not missing_fields else f"MISSING_{'_'.join(missing_fields).upper()}",
                    "duplicate_status": "UNIQUE"
                }

                # 1. Check Rejection: Test data or opted out or malformed
                if opt_out or contact_suppressed or is_test_record:
                    src_rejected += 1
                    prov_entry["quality_status"] = "REJECTED_TEST_OR_OPT_OUT"
                    rejected_records.append({
                        "lead_id": lead_id,
                        "name": name,
                        "email": email,
                        "mobile_number": mobile,
                        "college_name": college,
                        "passing_year": passing_year,
                        "rejection_reason": (
                            "OPTED_OUT_OR_SUPPRESSED" if (opt_out or contact_suppressed)
                            else "TEST_DATA_FIXTURE"
                        ),
                        "source_name": record_source_name,
                        "source_file": str(src.get("file_path", src_name))
                    })
                    provenance_records.append(prov_entry)
                    continue

                if (email and not email_valid) or (mobile and not mobile_valid):
                    src_rejected += 1
                    rej_reason = email_note if (email and not email_valid) else mobile_note
                    prov_entry["quality_status"] = f"REJECTED_{rej_reason}"
                    rejected_records.append({
                        "lead_id": lead_id,
                        "name": name,
                        "email": email,
                        "mobile_number": mobile,
                        "college_name": college,
                        "passing_year": passing_year,
                        "rejection_reason": rej_reason,
                        "source_name": record_source_name,
                        "source_file": str(src.get("file_path", src_name))
                    })
                    provenance_records.append(prov_entry)
                    continue

                # 2. Check Incompleteness (any of 5 fields missing)
                if missing_fields:
                    src_incomplete += 1
                    incomplete_records.append({
                        "lead_id": lead_id,
                        "name": name,
                        "email": email,
                        "mobile_number": mobile,
                        "college_name": college,
                        "passing_year": passing_year,
                        "missing_fields": "; ".join(missing_fields),
                        "source_name": record_source_name,
                        "source_file": str(src.get("file_path", src_name))
                    })
                    provenance_records.append(prov_entry)
                    continue

                # 3. Check Source Permission & Quarantine BEFORE deduplication.
                # Unauthorized rows must never reserve an email/phone key and block
                # a later row from a genuinely approved source.
                if not is_row_authorized:
                    src_quarantined += 1
                    prov_entry["contact_source_status"] = "QUARANTINED_UNAUTHORIZED"
                    quarantined_records.append({
                        "lead_id": lead_id,
                        "name": name,
                        "email": email,
                        "mobile_number": mobile,
                        "college_name": college,
                        "passing_year": passing_year,
                        "quarantine_reason": "NO_DOCUMENTED_PERMISSION_OR_REDISTRIBUTION_RIGHTS",
                        "source_name": record_source_name,
                        "source_file": str(src.get("file_path", src_name))
                    })
                    provenance_records.append(prov_entry)
                    continue

                # 4. Deduplicate only rows that have passed the authorization gate.
                email_key = f"em:{email}"
                phone_key = f"ph:{mobile}"
                is_duplicate = (email_key in seen_contacts) or (phone_key in seen_contacts)

                if is_duplicate:
                    src_duplicate += 1
                    dup_of = seen_contacts.get(email_key) or seen_contacts.get(phone_key)
                    dup_reason = "DUPLICATE_EMAIL" if email_key in seen_contacts else "DUPLICATE_MOBILE"
                    prov_entry["duplicate_status"] = f"DUPLICATE_OF_{dup_of}"
                    duplicate_records.append({
                        "lead_id": lead_id,
                        "name": name,
                        "email": email,
                        "mobile_number": mobile,
                        "college_name": college,
                        "passing_year": passing_year,
                        "duplicate_of_lead_id": dup_of,
                        "duplicate_match_key": dup_reason,
                        "source_name": record_source_name
                    })
                    provenance_records.append(prov_entry)
                    continue

                seen_contacts[email_key] = lead_id
                seen_contacts[phone_key] = lead_id

                # 5. Record Qualifies as Genuine Delivered Client Lead!
                src_eligible += 1
                prov_entry["quality_status"] = "DELIVERABLE_LEAD"
                eligible_leads.append({
                    "name": name,
                    "email": email,
                    "mobile_number": mobile,
                    "college_name": college,
                    "passing_year": passing_year
                })
                provenance_records.append(prov_entry)

            source_summary.append({
                "source_name": src_name,
                "source_type": src_type,
                "total_records": src_total,
                "eligible": src_eligible,
                "incomplete": src_incomplete,
                "quarantined": src_quarantined,
                "duplicate": src_duplicate,
                "rejected": src_rejected
            })

        # Write output deliverables
        self._write_csv(self.client_leads_csv, eligible_leads, CLIENT_COLUMNS)
        self._write_csv(self.lead_provenance_csv, provenance_records, [
            "lead_id", "source_name", "source_type", "source_url_or_file",
            "collected_at", "permission_or_authorization_reference",
            "contact_source_status", "quality_status", "duplicate_status"
        ])
        self._write_csv(self.incomplete_records_csv, incomplete_records, [
            "lead_id", "name", "email", "mobile_number", "college_name", "passing_year",
            "missing_fields", "source_name", "source_file"
        ])
        self._write_csv(self.duplicate_records_csv, duplicate_records, [
            "lead_id", "name", "email", "mobile_number", "college_name", "passing_year",
            "duplicate_of_lead_id", "duplicate_match_key", "source_name"
        ])
        self._write_csv(self.quarantined_records_csv, quarantined_records, [
            "lead_id", "name", "email", "mobile_number", "college_name", "passing_year",
            "quarantine_reason", "source_name", "source_file"
        ])
        self._write_csv(self.rejected_records_csv, rejected_records, [
            "lead_id", "name", "email", "mobile_number", "college_name", "passing_year",
            "rejection_reason", "source_name", "source_file"
        ])

        return {
            "total_scanned": total_scanned,
            "sources_processed": len(sources),
            "eligible_client_leads": len(eligible_leads),
            "newly_added_leads": len(eligible_leads) - len(previously_delivered_leads),
            "incomplete_records": len(incomplete_records),
            "duplicate_records": len(duplicate_records),
            "quarantined_records": len(quarantined_records),
            "rejected_records": len(rejected_records),
            "provenance_tracked": len(provenance_records),
            "client_leads_csv": str(self.client_leads_csv),
            "source_summary": source_summary
        }

    def _write_csv(self, path: Path, records: List[Dict[str, Any]], fieldnames: List[str]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
            writer.writeheader()
            for r in records:
                writer.writerow(r)
