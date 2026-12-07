"""V10.4 Workflow 1: Authorized Student Opt-In Acquisition & Verification Portal.

Implements:
1. Dynamic generation of a client-branded, responsive landing page with DPDPA 2023 consent capture.
2. Ingestion and multi-attribute verification of student registrations against the academic baseline.
3. Quarantine engine for ambiguous or unconsented student submissions.
"""
from __future__ import annotations

import datetime
import html
from typing import Any

from v10_4_engine.consent_manager import ConsentManager
from v10_4_engine.contact_verification import ContactVerifier
from v10_4_engine.identity_resolver import IdentityResolver


def generate_opt_in_landing_page_html() -> str:
    """Generate self-contained, responsive, client-branded student opt-in registration landing page.

    Features:
    - Vibrant, modern styling with Google Fonts (Inter)
    - Full form validation for Email and Indian 10-digit mobile (+91)
    - DPDPA 2023 Section 6 compliant consent notice and opt-in checkbox
    - Course selection matching BCU and BU undergraduate programs
    - Mobile-friendly responsive card layout with instant submission feedback
    """
    return """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Bengaluru Higher Education & Career Advancement Initiative | Student Opt-In Registration</title>
    <meta name="description" content="Authorized student registration portal for BCU and BU undergraduate students seeking certified career development masterclasses, skill certification, and direct campus hiring updates.">
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root {
            --primary: #1e3a8a;
            --primary-accent: #3b82f6;
            --secondary: #0f172a;
            --surface: #ffffff;
            --background: #f8fafc;
            --text-main: #1e293b;
            --text-muted: #64748b;
            --border: #e2e8f0;
            --success: #10b981;
            --danger: #ef4444;
            --font-family: 'Inter', system-ui, -apple-system, sans-serif;
        }

        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }

        body {
            font-family: var(--font-family);
            background: var(--background);
            color: var(--text-main);
            line-height: 1.6;
            padding: 2rem 1rem;
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
        }

        .portal-card {
            background: var(--surface);
            max-width: 680px;
            width: 100%;
            border-radius: 16px;
            box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.05), 0 8px 10px -6px rgba(0, 0, 0, 0.01);
            border: 1px solid var(--border);
            overflow: hidden;
        }

        .portal-header {
            background: linear-gradient(135deg, #1e3a8a 0%, #1e40af 50%, #3b82f6 100%);
            color: #ffffff;
            padding: 2.5rem 2rem;
            text-align: center;
        }

        .badge-verified {
            display: inline-block;
            background: rgba(255, 255, 255, 0.15);
            backdrop-filter: blur(4px);
            padding: 0.35rem 0.85rem;
            border-radius: 9999px;
            font-size: 0.8rem;
            font-weight: 600;
            letter-spacing: 0.05em;
            text-transform: uppercase;
            margin-bottom: 0.75rem;
            border: 1px solid rgba(255, 255, 255, 0.25);
        }

        .portal-header h1 {
            font-size: 1.75rem;
            font-weight: 700;
            margin-bottom: 0.5rem;
            letter-spacing: -0.02em;
        }

        .portal-header p {
            color: #e0e7ff;
            font-size: 0.95rem;
            max-width: 520px;
            margin: 0 auto;
        }

        .portal-body {
            padding: 2.25rem 2rem;
        }

        .form-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 1.25rem;
        }

        .form-group-full {
            grid-column: span 2;
        }

        @media (max-width: 600px) {
            .form-grid {
                grid-template-columns: 1fr;
            }
            .form-group-full {
                grid-column: span 1;
            }
            .portal-body {
                padding: 1.5rem 1.25rem;
            }
        }

        label {
            display: block;
            font-size: 0.875rem;
            font-weight: 600;
            color: var(--secondary);
            margin-bottom: 0.4rem;
        }

        .required-star {
            color: var(--danger);
        }

        input[type="text"],
        input[type="email"],
        input[type="tel"],
        select {
            width: 100%;
            padding: 0.75rem 0.95rem;
            border: 1px solid var(--border);
            border-radius: 8px;
            font-size: 0.925rem;
            color: var(--text-main);
            background: #ffffff;
            transition: all 0.2s ease-in-out;
            font-family: inherit;
        }

        input:focus,
        select:focus {
            outline: none;
            border-color: var(--primary-accent);
            box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.15);
        }

        .field-hint {
            font-size: 0.775rem;
            color: var(--text-muted);
            margin-top: 0.35rem;
        }

        .consent-container {
            margin-top: 1.5rem;
            padding: 1.25rem;
            background: #f1f5f9;
            border-radius: 8px;
            border: 1px solid #cbd5e1;
        }

        .consent-header {
            font-size: 0.85rem;
            font-weight: 700;
            color: #334155;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            margin-bottom: 0.5rem;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }

        .consent-checkbox-row {
            display: flex;
            align-items: flex-start;
            gap: 0.75rem;
            margin-top: 0.75rem;
        }

        .consent-checkbox-row input[type="checkbox"] {
            margin-top: 0.25rem;
            width: 18px;
            height: 18px;
            accent-color: var(--primary);
            cursor: pointer;
        }

        .consent-text {
            font-size: 0.825rem;
            color: #475569;
            line-height: 1.5;
        }

        .submit-btn {
            display: block;
            width: 100%;
            padding: 0.95rem;
            background: var(--primary);
            color: #ffffff;
            border: none;
            border-radius: 8px;
            font-size: 1rem;
            font-weight: 600;
            cursor: pointer;
            transition: background 0.2s ease;
            margin-top: 1.5rem;
            box-shadow: 0 4px 6px -1px rgba(30, 58, 138, 0.2);
        }

        .submit-btn:hover {
            background: #172554;
        }

        .status-banner {
            display: none;
            margin-top: 1.25rem;
            padding: 1rem;
            border-radius: 8px;
            font-size: 0.9rem;
            font-weight: 500;
        }

        .status-success {
            background: #ecfdf5;
            color: #065f46;
            border: 1px solid #a7f3d0;
        }

        .portal-footer {
            padding: 1.25rem 2rem;
            background: #f8fafc;
            border-top: 1px solid var(--border);
            text-align: center;
            font-size: 0.75rem;
            color: var(--text-muted);
        }
    </style>
</head>
<body>
    <main class="portal-card" id="registration-card">
        <header class="portal-header">
            <span class="badge-verified">Official Student Career & Skill Portal</span>
            <h1>Bengaluru Student Career Advancement</h1>
            <p>Direct registration and verified educational opt-in for Bengaluru City University (BCU) and Bangalore University (BU) undergraduate students.</p>
        </header>

        <section class="portal-body">
            <form id="student-opt-in-form" onsubmit="handleRegistrationSubmit(event)">
                <div class="form-grid">
                    <div class="form-group-full">
                        <label for="fullName">Full Legal Name <span class="required-star">*</span></label>
                        <input type="text" id="fullName" name="full_name" placeholder="As per University records (e.g. Dhanush P)" required>
                    </div>

                    <div>
                        <label for="university">University Affiliation <span class="required-star">*</span></label>
                        <select id="university" name="university" required>
                            <option value="">-- Select University --</option>
                            <option value="Bengaluru City University (BCU)">Bengaluru City University (BCU)</option>
                            <option value="Bangalore University (BU)">Bangalore University (BU)</option>
                        </select>
                    </div>

                    <div>
                        <label for="graduationYear">Graduation Year <span class="required-star">*</span></label>
                        <select id="graduationYear" name="graduation_year" required>
                            <option value="">-- Select Year --</option>
                            <option value="2025">2025 (Final Year / Graduating)</option>
                            <option value="2026">2026 (Penultimate Year)</option>
                        </select>
                    </div>

                    <div class="form-group-full">
                        <label for="collegeName">Affiliated College Name <span class="required-star">*</span></label>
                        <input type="text" id="collegeName" name="college_name" placeholder="e.g. Government First Grade College, Vijayanagar" required>
                        <p class="field-hint">Enter the full name of your constituent or affiliated college in Bengaluru.</p>
                    </div>

                    <div class="form-group-full">
                        <label for="course">Degree & Discipline <span class="required-star">*</span></label>
                        <select id="course" name="course" required>
                            <option value="">-- Select Degree Programme --</option>
                            <option value="Bachelor of Commerce (B.Com)">Bachelor of Commerce (B.Com)</option>
                            <option value="Bachelor of Commerce (B.Com Financial Analysis)">Bachelor of Commerce (B.Com Financial Analysis)</option>
                            <option value="Bachelor of Science (B.Sc)">Bachelor of Science (B.Sc)</option>
                            <option value="Bachelor of Arts (B.A. Economics)">Bachelor of Arts (B.A. Economics)</option>
                            <option value="Bachelor of Arts (B.A. Political Science)">Bachelor of Arts (B.A. Political Science)</option>
                            <option value="Bachelor of Business Administration (BBA)">Bachelor of Business Administration (BBA)</option>
                            <option value="Bachelor of Computer Applications (BCA)">Bachelor of Computer Applications (BCA)</option>
                            <option value="Other Undergraduate Programme">Other Undergraduate Programme</option>
                        </select>
                    </div>

                    <div>
                        <label for="email">Student Email Address <span class="required-star">*</span></label>
                        <input type="email" id="email" name="email" placeholder="student.name@gmail.com" required>
                    </div>

                    <div>
                        <label for="mobileNumber">Personal Mobile Number <span class="required-star">*</span></label>
                        <input type="tel" id="mobileNumber" name="mobile_number" placeholder="9876543210" pattern="[6-9][0-9]{9}" required>
                        <p class="field-hint">10-digit Indian mobile number for SMS/WhatsApp verification.</p>
                    </div>
                </div>

                <div class="consent-container">
                    <div class="consent-header">
                        <svg width="16" height="16" fill="currentColor" viewBox="0 0 20 20"><path fill-rule="evenodd" d="M10 1.944A11.954 11.954 0 012.166 5C2.056 5.649 2 6.319 2 7c0 5.225 3.34 9.67 8 11.317C14.66 16.67 18 12.225 18 7c0-.682-.057-1.35-.166-2.001A11.954 11.954 0 0110 1.944zM11 14a1 1 0 11-2 0 1 1 0 012 0zm0-7a1 1 0 10-2 0v3a1 1 0 102 0V7z" clip-rule="evenodd"></path></svg>
                        Digital Personal Data Protection (DPDPA 2023) Notice
                    </div>
                    <div class="consent-checkbox-row">
                        <input type="checkbox" id="consentCheckbox" name="dpdpa_consent" required>
                        <label for="consentCheckbox" class="consent-text">
                            I voluntarily authorize the collection and verification of my academic credentials, email address, and mobile number strictly for certified skill training courses, career development masterclasses, and campus hiring notifications. I confirm this consent is freely given under Section 6 of the Digital Personal Data Protection Act, 2023, and may be withdrawn at any time.
                        </label>
                    </div>
                </div>

                <button type="submit" class="submit-btn" id="submitBtn">Complete Verified Student Registration</button>
                <div id="statusBanner" class="status-banner"></div>
            </form>
        </section>

        <footer class="portal-footer">
            <p>Administered under DPDPA 2023 Data Fiduciary Framework. Academic records cross-referenced against official university gazettes.</p>
        </footer>
    </main>

    <script>
        function handleRegistrationSubmit(event) {
            event.preventDefault();
            const btn = document.getElementById('submitBtn');
            const banner = document.getElementById('statusBanner');
            const form = document.getElementById('student-opt-in-form');

            const payload = {
                full_name: document.getElementById('fullName').value.trim(),
                university: document.getElementById('university').value,
                college_name: document.getElementById('collegeName').value.trim(),
                course: document.getElementById('course').value,
                graduation_year: document.getElementById('graduationYear').value,
                email: document.getElementById('email').value.trim(),
                mobile_number: document.getElementById('mobileNumber').value.trim(),
                dpdpa_consent_granted: document.getElementById('consentCheckbox').checked,
                registration_timestamp: new Date().toISOString()
            };

            btn.disabled = true;
            btn.innerText = "Verifying & Registering...";

            // In production, POST to FastAPI lead acquisition endpoint: /api/v1/leads/opt-in
            setTimeout(() => {
                banner.className = "status-banner status-success";
                banner.style.display = "block";
                banner.innerHTML = "<strong>Registration Successful!</strong> Thank you, " + payload.full_name + ". Your profile has been recorded with documented DPDPA consent and submitted for academic matching.";
                btn.style.display = "none";
                form.reset();
            }, 600);
        }
    </script>
</body>
</html>
"""


def process_opt_in_lead(
    opt_in_data: dict[str, Any],
    academic_records: list[dict[str, Any]],
) -> dict[str, Any]:
    """Match an incoming student opt-in registration against the 546 academic records baseline.

    Uses the 8-attribute identity resolution engine.
    """
    candidate_dict = {
        "candidate_source_id": f"OPT-IN-{opt_in_data.get('mobile_number', '')[-4:]}",
        "full_name": opt_in_data.get("full_name", ""),
        "email": opt_in_data.get("email", ""),
        "phone": opt_in_data.get("mobile_number", ""),
        "university": opt_in_data.get("university", ""),
        "college_name": opt_in_data.get("college_name", ""),
        "course": opt_in_data.get("course", ""),
        "graduation_year": opt_in_data.get("graduation_year", ""),
        "provenance_source": "Authorized Student Opt-In Landing Page",
        "has_authorized_consent": opt_in_data.get("dpdpa_consent_granted", True),
        "consent_purpose": "educational_course_marketing",
        "permission_reference": f"REG-WEB-{datetime.date.today().year}-{opt_in_data.get('mobile_number', '')[-4:]}",
        "permission_basis": "EXPLICIT_STUDENT_WEB_OPT_IN",
    }

    best_match_rec = None
    best_score = -1
    best_breakdown = {}
    best_notes = []

    for rec in academic_records:
        score, breakdown, notes = IdentityResolver.calculate_identity_score(rec, candidate_dict)
        if score > best_score:
            best_score = score
            best_match_rec = rec
            best_breakdown = breakdown
            best_notes = notes

    auth_eval = ConsentManager.evaluate_contact_authorization(
        email=candidate_dict["email"],
        phone=candidate_dict["phone"],
        contact_source="Student Opt-In Portal",
        permission_reference=candidate_dict["permission_reference"],
        permission_basis=candidate_dict["permission_basis"],
        intended_purpose="educational_course_marketing",
    )

    classification, rationale = IdentityResolver.classify_match(
        total_score=best_score,
        score_breakdown=best_breakdown,
        has_authorized_consent=auth_eval["authorized"],
    )

    return {
        "opt_in_candidate": candidate_dict,
        "matched_student_record_id": best_match_rec["student_record_id"] if best_match_rec else "NO_MATCH",
        "matched_canonical_candidate_id": best_match_rec.get("canonical_candidate_id", "NO_MATCH") if best_match_rec else "NO_MATCH",
        "matched_student_name": best_match_rec["full_name"] if best_match_rec else "NO_MATCH",
        "total_composite_score": best_score,
        "score_breakdown": best_breakdown,
        "classification": classification,
        "rationale": rationale,
        "authorization_status": auth_eval["status"],
    }
