"""V10.6 Authorized Contact Acquisition Strategy Engine.

Details and implements the 5 prioritized acquisition channels:
1. Direct Student Registration & Opt-In Campaigns.
2. College Placement Cells & TPO-Distributed Registration Links.
3. University-Authorized Student Contact Programmes.
4. Licensed Providers Due Diligence & Consent Authorization.
5. Client-Provided Student Contact List Ingestion Specification.
"""
from __future__ import annotations

import csv
import os
from pathlib import Path
import re
from typing import Any, Dict, List
import urllib.parse

from v10_5_engine.college_partnerships import generate_tpo_partnership_kit

BASE_DIR = Path(__file__).resolve().parent.parent


class AcquisitionStrategyManager:
    """Manages the 5 prioritized contact acquisition routes."""

    @classmethod
    def get_acquisition_channels_overview(cls) -> List[Dict[str, Any]]:
        """Return operational specifications across all 5 authorized channels."""
        return [
            {
                "channel_priority": 1,
                "channel_name": "Direct Student Opt-In Registration Campaign",
                "operational_status": "PRODUCTION_OPERATIONAL",
                "mechanism": "Responsive web portal (opt_in_campaign_template.html) connected to FastAPI /api/register.",
                "verification_protocol": "Two-factor verification: Live 6-digit SMS OTP via /api/verify-otp + Cryptographic email confirmation link via /verify-email.",
                "consent_architecture": "Affirmative, voluntary opt-in with separate Email and Mobile/WhatsApp consent checkboxes.",
                "data_integrity": "100% student-owned; zero guessing; immediate persistence in SQLite leads.db.",
                "statutory_compliance": "Current: IT Act 2000 Section 43A, SPDI Rules 2011, TRAI TCCCPR 2018. Prospective: Aligned with DPDPA 2023 (May 2027).",
            },
            {
                "channel_priority": 2,
                "channel_name": "College Placement Cells & TPO-Distributed Registration Links",
                "operational_status": "READY_FOR_DEPLOYMENT",
                "mechanism": "Distribution of custom college-branded registration URLs and QR posters through Training & Placement Officers.",
                "verification_protocol": "Individual student mobile OTP + institutional placement roster confirmation.",
                "consent_architecture": "Bilateral institutional collaboration with student voluntary registration.",
                "data_integrity": "Permits independent verification of college_name from college TPO distribution logs.",
                "statutory_compliance": "Institutional notice circulars with direct student consent.",
            },
            {
                "channel_priority": 3,
                "channel_name": "University-Authorized Student Contact Programmes",
                "operational_status": "FRAMEWORK_PREPARED",
                "mechanism": "Formal bilateral MoU with Central Placement Directorates (BU CPIR and BCU Central College Placement Cell).",
                "verification_protocol": "University student registration numbers cross-referenced against official university enrollment databases.",
                "consent_architecture": "University-sanctioned career readiness initiative with student opt-in.",
                "data_integrity": "Highest institutional authority; verified university identifiers.",
                "statutory_compliance": "Governed by bilateral Institutional Data Processing Agreement.",
            },
            {
                "channel_priority": 4,
                "channel_name": "Licensed Providers with Explicit Authorization",
                "operational_status": "EVALUATED_RESTRICTED",
                "mechanism": "Enterprise partnerships with student career platforms (e.g. Unstop, Superset, Internshala).",
                "verification_protocol": "Platform OAuth / API token validation with student direct challenge opt-in.",
                "consent_architecture": "Strict purpose limitation check: Recruitment/job application consent CANNOT be repurposed for edtech course marketing.",
                "data_integrity": "Restricted strictly to candidates who voluntarily register for client-sponsored challenges.",
                "statutory_compliance": "Mandates fresh student consent for educational course communications under TRAI and DPDPA rules.",
            },
            {
                "channel_priority": 5,
                "channel_name": "Client-Provided Student Contact Lists",
                "operational_status": "INGESTION_SPECIFICATION_READY",
                "mechanism": "Ingestion of client-provided CSV rosters via inputs/authorized_contacts.csv.",
                "verification_protocol": "Automated verification filter: Rejects RFC 2606 reserved domains (example.com), placeholder phones (9876500...), and unconsented public records.",
                "consent_architecture": "Requires documented collection permission reference and allowed use scope.",
                "data_integrity": "Cross-referenced against 540 baseline students before attachment.",
                "statutory_compliance": "Client acts as primary Data Fiduciary certifying lawful collection.",
            },
        ]

    @classmethod
    def generate_tpo_distribution_guide(cls, output_path: Path) -> List[Dict[str, Any]]:
        """Generate college-specific registration URLs for TPO distribution."""
        output_path.parent.mkdir(parents=True, exist_ok=True)
        colleges = generate_tpo_partnership_kit(target_count=50)

        base_url = os.environ.get("PUBLIC_BASE_URL", "https://admissions.educationinitiative.org.in").rstrip("/")

        guide_rows: List[Dict[str, Any]] = []
        for col in colleges:
            code = re.sub(r"[^a-zA-Z0-9]", "", col["college_name"])[:10].upper()
            campaign_id = f"CAMP_TPO_{code}"
            params = {
                "university": col["university"],
                "college": col["college_name"],
                "campaign": campaign_id,
            }
            q_str = urllib.parse.urlencode(params)
            reg_url = f"{base_url}/register?{q_str}"
            qr_url = f"{base_url}/qr?{q_str}"

            guide_rows.append({
                "college_name": col["college_name"],
                "university": col["university"],
                "tpo_designation": col["tpo_designation"],
                "official_tpo_email": col["official_email"],
                "campaign_id": campaign_id,
                "student_registration_url": reg_url,
                "qr_poster_url": qr_url,
                "source_url": col["source_url"],
                "distribution_status": "READY_FOR_DISPATCH",
            })

        fieldnames = [
            "college_name",
            "university",
            "tpo_designation",
            "official_tpo_email",
            "campaign_id",
            "student_registration_url",
            "qr_poster_url",
            "source_url",
            "distribution_status",
        ]
        with open(output_path, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(guide_rows)

        return guide_rows
