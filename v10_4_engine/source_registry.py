"""V10.4 Authorized Source Registry and External Provider Governance Engine.

Explicitly distinguishes between:
1. Feasibility Register (Investigated / Feasibility Evaluated only) vs Active Authorized Partnerships.
2. DPDPA 2023 Section 6 Consent Purpose Limitation: Recruitment/hiring consent on platforms
   (Unstop/Superset/Internshala) CANNOT legally be converted into marketing leads for training courses.
"""
from __future__ import annotations

from typing import Any


def get_authorized_source_registry() -> list[dict[str, Any]]:
    """Return comprehensive registry of official and prospective acquisition channels."""
    return [
        {
            "source_id": "SRC-INST-BCU-TPO",
            "organization_channel": "BCU Central College Training & Placement Cell",
            "source_category": "Official University Placement Cell",
            "domain_or_portal": "bcu.ac.in/placement",
            "registry_status": "TAXONOMY_FEASIBILITY_REGISTER_INVESTIGATED_ONLY",
            "operational_authorization_status": "REQUIRES_FORMAL_MOU",
            "access_protocol": "Official Institutional MoU / Recruiter Registration",
            "dpdpa_consent_purpose_limitation": "CAMPUS_HIRING_ONLY; requires separate bilateral student opt-in for edtech course marketing.",
            "personal_contact_availability": "Accessible exclusively to verified recruiters for registered 2025/2026 students.",
            "production_integration_state": "INVESTIGATED_NOT_TESTED",
            "client_action_required": "Execute bilateral institutional outreach and formal MoU with BCU Placement Directorate.",
        },
        {
            "source_id": "SRC-INST-BU-CPIR",
            "organization_channel": "BU Jnana Bharathi Centre for Placements and Industry Relations",
            "source_category": "Official University Placement Cell",
            "domain_or_portal": "bangaloreuniversity.karnataka.gov.in/cpir",
            "registry_status": "TAXONOMY_FEASIBILITY_REGISTER_INVESTIGATED_ONLY",
            "operational_authorization_status": "REQUIRES_FORMAL_MOU",
            "access_protocol": "Formal Placement Cell MoU / TPO Directory Integration",
            "dpdpa_consent_purpose_limitation": "CAMPUS_HIRING_ONLY; edtech commercial reselling strictly prohibited without student opt-in.",
            "personal_contact_availability": "Accessible to authorized hiring partners for participating departments.",
            "production_integration_state": "INVESTIGATED_NOT_TESTED",
            "client_action_required": "Execute formal MoU with BU CPIR Placement Cell.",
        },
        {
            "source_id": "SRC-INST-AFF-COL",
            "organization_channel": "Audited Affiliated Colleges TPO Consortium (484 Colleges)",
            "source_category": "Affiliated College Career Offices",
            "domain_or_portal": "Individual college official domains (.ac.in / .edu.in)",
            "registry_status": "TAXONOMY_FEASIBILITY_REGISTER_INVESTIGATED_ONLY",
            "operational_authorization_status": "REQUIRES_COLLEGE_SPECIFIC_AGREEMENT",
            "access_protocol": "Bilateral Training & Placement Officer Outreach (Workflow 2)",
            "dpdpa_consent_purpose_limitation": "CAREER_SERVICES_ONLY; cold bulk SMS/telemarketing prohibited by TRAI regulations.",
            "personal_contact_availability": "Held by constituent colleges (e.g., BMS, Mount Carmel, St. Joseph's, GFGCs).",
            "production_integration_state": "INVESTIGATED_NOT_TESTED",
            "client_action_required": "Deploy College Outreach Kit across targeted high-enrolment affiliated colleges.",
        },
        {
            "source_id": "SRC-PLAT-UNSTOP",
            "organization_channel": "Unstop Early Career Platform (unstop.com)",
            "source_category": "Student Opt-In Early Career SaaS",
            "domain_or_portal": "unstop.com",
            "registry_status": "TAXONOMY_FEASIBILITY_REGISTER_INVESTIGATED_ONLY",
            "operational_authorization_status": "ENTERPRISE_CONTRACT_REQUIRED",
            "access_protocol": "Enterprise Recruiter Dashboard / Sponsored Campus Challenges",
            "dpdpa_consent_purpose_limitation": "RECRUITMENT_COMPETITION_CONSENT_ONLY; student consent for job challenges does NOT convey consent for third-party course marketing (DPDPA Sec 6).",
            "personal_contact_availability": "Available ONLY for students who actively register for client-sponsored events.",
            "production_integration_state": "INVESTIGATED_NOT_TESTED",
            "client_action_required": "Set up enterprise recruiter account and launch sponsored skill-building challenge.",
        },
        {
            "source_id": "SRC-PLAT-SUPERSET",
            "organization_channel": "Superset Placement Automation (joinsuperset.com)",
            "source_category": "University Placement SaaS Platform",
            "domain_or_portal": "joinsuperset.com",
            "registry_status": "TAXONOMY_FEASIBILITY_REGISTER_INVESTIGATED_ONLY",
            "operational_authorization_status": "COLLEGE_TPO_INVITE_REQUIRED",
            "access_protocol": "Recruiter Account authorized by participating college placement offices",
            "dpdpa_consent_purpose_limitation": "HIRING_PIPELINE_CONSENT_ONLY; student placement consent cannot be legally exported for external commercial marketing.",
            "personal_contact_availability": "Accessible solely for student applicants to client job/internship postings.",
            "production_integration_state": "INVESTIGATED_NOT_TESTED",
            "client_action_required": "Obtain placement drive invites from partner college TPOs on Superset.",
        },
        {
            "source_id": "SRC-PLAT-INTERNSHALA",
            "organization_channel": "Internshala Student Internship Portal (internshala.com)",
            "source_category": "Student Opt-In Internship Portal",
            "domain_or_portal": "internshala.com",
            "registry_status": "TAXONOMY_FEASIBILITY_REGISTER_INVESTIGATED_ONLY",
            "operational_authorization_status": "EMPLOYER_REGISTRATION_REQUIRED",
            "access_protocol": "Employer Account / Internship Posting Dashboard",
            "dpdpa_consent_purpose_limitation": "INTERNSHIP_APPLICATION_CONSENT_ONLY; student applicant details cannot be used for unrelated edtech telemarketing.",
            "personal_contact_availability": "Available only for student applicants who apply to active employer listings.",
            "production_integration_state": "INVESTIGATED_NOT_TESTED",
            "client_action_required": "Register employer account and post certified internship/training programs.",
        },
        {
            "source_id": "SRC-MOU-DIRECT",
            "organization_channel": "Client Consented Student Registration Portal (Workflow 1)",
            "source_category": "Direct Student Opt-In Ingestion",
            "domain_or_portal": "Client Campaign Landing Page / inputs/authorized_contacts.csv",
            "registry_status": "ACTIVE_PRODUCTION_CAPABLE",
            "operational_authorization_status": "FULLY_AUTHORIZED_UPON_STUDENT_SUBMISSION",
            "access_protocol": "Ingestion of signed digital consent forms via FastAPI / verified CSV import",
            "dpdpa_consent_purpose_limitation": "DIRECT_EDUCATIONAL_MARKETING_PERMITTED (Specific affirmative opt-in captured).",
            "personal_contact_availability": "Provides 100% genuine personal email, mobile, and academic metadata.",
            "production_integration_state": "TESTED_AND_READY",
            "client_action_required": "Publish opt-in campaign landing page and deploy registration link/QR codes.",
        },
        {
            "source_id": "SRC-PUB-GAZETTE",
            "organization_channel": "Official Public University Academic Gazettes (16 Official Sources)",
            "source_category": "Public Academic Merit Gazette",
            "domain_or_portal": "bcu.ac.in; bangaloreuniversity.karnataka.gov.in; buofc.inhawk.com",
            "registry_status": "ACTIVE_PRODUCTION_CAPABLE",
            "operational_authorization_status": "PUBLIC_ACADEMIC_AUTHENTICATION_ONLY",
            "access_protocol": "Public HTTPS Web Publication / Official PDF Gazettes",
            "dpdpa_consent_purpose_limitation": "UNAUTHORIZED_FOR_DIRECT_MARKETING (Does NOT grant consent for cold calls or SMS outreach).",
            "personal_contact_availability": "Zero personal student emails/mobiles published in official public gazettes.",
            "production_integration_state": "TESTED_AND_AUTHENTICATED",
            "client_action_required": "Use strictly for academic baseline verification and identity matching.",
        },
    ]


def get_provider_capability_audit() -> list[dict[str, Any]]:
    """Return rigorous due diligence evaluation across external platforms."""
    return [
        {
            "provider_name": "Unstop (formerly Dare2Compete)",
            "platform_type": "Student Opt-In Early Career & Hackathon Network",
            "technical_integration_feasibility": "FEASIBLE via Recruiter API / Challenge Ingestion Webhooks",
            "dpdpa_consent_purpose_limitation": "PURPOSE_LIMITED: Student profile data provided for hiring/competitions CANNOT be used for cold course marketing without separate opt-in.",
            "requires_legal_agreement": "Yes - Recruiter Enterprise Contract & Data Security Addendum.",
            "current_pipeline_integration_status": "INVESTIGATED_ONLY (No active enterprise credentials configured).",
            "estimated_lead_time_days": "5-10 business days for corporate onboarding and campaign setup.",
            "recommendation": "Deploy sponsored university skill assessment; capture direct student opt-in on registration.",
        },
        {
            "provider_name": "Superset (joinsuperset.com)",
            "platform_type": "Institutional Placement Automation SaaS",
            "technical_integration_feasibility": "FEASIBLE via University Placement Office Employer Portal",
            "dpdpa_consent_purpose_limitation": "STRICTLY_PURPOSE_LIMITED: Placement Cell data is legally restricted to employment drives; commercial marketing exports violate platform terms.",
            "requires_legal_agreement": "Yes - Placement Drive MoU with participating college career centers.",
            "current_pipeline_integration_status": "INVESTIGATED_ONLY (Requires individual college placement office invitations).",
            "estimated_lead_time_days": "10-15 business days per affiliated college cluster.",
            "recommendation": "Coordinate with target college TPOs to receive placement/internship drive credentials.",
        },
        {
            "provider_name": "Internshala",
            "platform_type": "Early Career & Student Internship Portal",
            "technical_integration_feasibility": "FEASIBLE via Employer Dashboard / Webhooks",
            "dpdpa_consent_purpose_limitation": "PURPOSE_LIMITED: Candidates apply for specific internships; repurposing for training marketing without express consent violates DPDPA Section 6.",
            "requires_legal_agreement": "Yes - Employer Verification and Terms of Service Acceptance.",
            "current_pipeline_integration_status": "INVESTIGATED_ONLY (No corporate employer account deployed).",
            "estimated_lead_time_days": "1-3 business days for employer verification.",
            "recommendation": "Post certified training + internship opportunities to acquire consented applicants.",
        },
        {
            "provider_name": "University Training & Placement Cells (BCU & BU)",
            "platform_type": "Central University Placement Directorates",
            "technical_integration_feasibility": "FEASIBLE via Official Bilateral MoU and Campus Engagement Drives",
            "dpdpa_consent_purpose_limitation": "AUTHORIZED_UNDER_MOU: Direct campus drives with student opt-in provide fully compliant marketing consent.",
            "requires_legal_agreement": "Yes - Formal Institutional MoU with Director of Placements.",
            "current_pipeline_integration_status": "FRAMEWORK_PREPARED (Institutional Outreach Kit generated in V10.4).",
            "estimated_lead_time_days": "15-20 business days for institutional review and scheduling.",
            "recommendation": "Deploy V10.4 TPO Institutional Partnership Kit to initiate formal college engagements.",
        },
    ]
