"""V10.5 Workflow 1: Production Student Opt-In Acquisition & Multi-Step Verification Portal.

Features:
- Real FastAPI backend integration via fetch('/api/register')
- Live 2-step OTP verification UI via fetch('/api/verify-otp') and email confirmation
- Self-service consent withdrawal via fetch('/api/opt-out')
- Complete DOM-based XSS security hardening (textContent and strict DOM manipulation)
- Proactively aligned with DPDPA 2023 (May 2027) notice architecture and TRAI TCCCPR rules
"""
from __future__ import annotations

import html
from typing import Any


def generate_opt_in_landing_page_html() -> str:
    """Generate production-ready student registration portal HTML with live API hooks and zero XSS."""
    return """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta http-equiv="Content-Security-Policy" content="default-src 'self'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com; script-src 'self' 'unsafe-inline'; connect-src 'self';">
    <title>Bengaluru Higher Education & Career Advancement Initiative | Student Opt-In Portal</title>
    <meta name="description" content="Authorized student registration portal for BCU and BU undergraduate students seeking certified career development masterclasses, skill certification, and direct campus hiring updates.">
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root {
            --primary: #1e3a8a;
            --primary-accent: #2563eb;
            --secondary: #0f172a;
            --surface: #ffffff;
            --background: #f8fafc;
            --text-main: #1e293b;
            --text-muted: #64748b;
            --border: #e2e8f0;
            --success: #16a34a;
            --success-bg: #f0fdf4;
            --danger: #dc2626;
            --danger-bg: #fef2f2;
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
            max-width: 720px;
            width: 100%;
            border-radius: 16px;
            box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.05), 0 8px 10px -6px rgba(0, 0, 0, 0.01);
            border: 1px solid var(--border);
            overflow: hidden;
        }

        .portal-header {
            background: linear-gradient(135deg, #1e3a8a 0%, #1e40af 50%, #2563eb 100%);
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
            max-width: 540px;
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
            box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.15);
        }

        .field-hint {
            font-size: 0.775rem;
            color: var(--text-muted);
            margin-top: 0.35rem;
        }

        .consent-container {
            margin-top: 1.5rem;
            padding: 1.25rem;
            background: #f8fafc;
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

        .submit-btn:disabled {
            opacity: 0.6;
            cursor: not-allowed;
        }

        /* Multi-step Verification Section */
        .verification-card {
            display: none;
            margin-top: 1.75rem;
            padding: 1.5rem;
            background: var(--success-bg);
            border: 1px solid #bbf7d0;
            border-radius: 12px;
        }

        .verification-card h3 {
            font-size: 1.15rem;
            color: #14532d;
            margin-bottom: 0.5rem;
        }

        .verification-card p {
            font-size: 0.875rem;
            color: #166534;
            margin-bottom: 1rem;
        }

        .otp-group {
            display: flex;
            gap: 0.75rem;
            align-items: center;
            margin-bottom: 1rem;
        }

        .otp-input {
            max-width: 180px;
            font-size: 1.1rem;
            letter-spacing: 0.15em;
            text-align: center;
            font-weight: 700;
        }

        .verify-otp-btn {
            padding: 0.75rem 1.25rem;
            background: #15803d;
            color: #ffffff;
            border: none;
            border-radius: 8px;
            font-weight: 600;
            cursor: pointer;
        }

        .verify-otp-btn:hover {
            background: #166534;
        }

        .status-pill {
            display: inline-block;
            padding: 0.25rem 0.65rem;
            border-radius: 9999px;
            font-size: 0.75rem;
            font-weight: 700;
            text-transform: uppercase;
        }

        .pill-pending { background: #fef08a; color: #854d0e; }
        .pill-verified { background: #bbf7d0; color: #166534; }

        /* Opt-Out Section */
        .opt-out-section {
            margin-top: 2.5rem;
            padding-top: 1.5rem;
            border-top: 1px dashed var(--border);
        }

        .opt-out-section h4 {
            font-size: 0.9rem;
            color: var(--text-muted);
            margin-bottom: 0.5rem;
        }

        .opt-out-row {
            display: flex;
            gap: 0.75rem;
        }

        .opt-out-btn {
            background: #64748b;
            color: #ffffff;
            border: none;
            border-radius: 8px;
            padding: 0.65rem 1rem;
            font-size: 0.85rem;
            cursor: pointer;
            white-space: nowrap;
        }

        .opt-out-btn:hover {
            background: #475569;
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
                <input type="hidden" id="campaignId" name="campaign_id" value="CAMP_V10_5_PROD">

                <div class="form-grid">
                    <div class="form-group-full">
                        <label for="fullName">Full Legal Name <span class="required-star">*</span></label>
                        <input type="text" id="fullName" name="full_name" placeholder="As per University records (e.g. Dhanush P)" required minlength="2" maxlength="100">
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
                            <option value="2025">2025 (Graduating / Final Year)</option>
                            <option value="2026">2026 (Penultimate Year)</option>
                            <option value="2027">2027 (Pre-Final Year)</option>
                        </select>
                    </div>

                    <div class="form-group-full">
                        <label for="collegeName">Affiliated College Name <span class="required-star">*</span></label>
                        <input type="text" id="collegeName" name="college_name" placeholder="e.g. Government First Grade College, Vijayanagar" required minlength="2">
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
                        Educational Communication Consent & Statutory Notice
                    </div>
                    <div class="consent-checkbox-row">
                        <input type="checkbox" id="emailConsent" name="email_consent" checked>
                        <label for="emailConsent" class="consent-text">
                            I explicitly consent to receive course syllabus, webinar invitations, and academic masterclass updates via <strong>Email</strong>.
                        </label>
                    </div>
                    <div class="consent-checkbox-row">
                        <input type="checkbox" id="phoneConsent" name="phone_consent" checked>
                        <label for="phoneConsent" class="consent-text">
                            I explicitly consent to receive career counseling calls, SMS alerts, and <strong>WhatsApp notifications</strong> under TRAI TCCCPR regulations.
                        </label>
                    </div>
                    <p class="field-hint" style="margin-top: 0.75rem;">
                        <strong>Statutory Notice:</strong> Data is collected solely for certified skill programs and counseling. We adhere strictly to IT Act 2000 (Section 43A), SPDI Rules 2011, and proactively align with the Digital Personal Data Protection Act (DPDPA), 2023. You may withdraw consent at any time.
                    </p>
                </div>

                <button type="submit" class="submit-btn" id="submitBtn">Submit Voluntary Registration</button>
            </form>

            <!-- Step 2: Multi-step Verification Section -->
            <section id="verificationCard" class="verification-card" aria-live="polite">
                <h3>Registration Recorded! Step 2: Verify Your Identity</h3>
                <p id="leadNoticeText">Your profile is registered with Lead ID. Complete the verification steps below to activate your account.</p>

                <div style="margin-bottom: 1rem;">
                    <strong>Mobile Verification Status:</strong> <span id="phoneStatusPill" class="status-pill pill-pending">Pending Verification</span>
                </div>

                <div class="otp-group">
                    <label for="otpCode" style="margin-bottom: 0;">Enter 6-Digit OTP:</label>
                    <input type="text" id="otpCode" class="otp-input" placeholder="123456" maxlength="6" pattern="\\d{6}">
                    <button type="button" class="verify-otp-btn" id="verifyOtpBtn" onclick="handleVerifyOtp()">Verify Mobile OTP</button>
                </div>
                <div id="otpFeedback" style="font-size: 0.85rem; margin-bottom: 1rem;"></div>

                <div style="margin-top: 1rem; border-top: 1px solid #bbf7d0; padding-top: 1rem;">
                    <strong>Email Verification Status:</strong> <span id="emailStatusPill" class="status-pill pill-pending">Pending Verification</span>
                    <p style="margin-top: 0.5rem; font-size: 0.85rem;">
                        A confirmation link has been dispatched to your email. Click the link to confirm ownership:
                        <a id="emailVerifyLink" href="#" target="_blank" style="color: #15803d; font-weight: 600;">Confirm Email Address</a>
                    </p>
                </div>
            </section>

            <!-- Consent Withdrawal / Opt-Out Section -->
            <section class="opt-out-section">
                <h4>Consent Withdrawal & Self-Service Unsubscribe</h4>
                <p style="font-size: 0.8rem; color: var(--text-muted); margin-bottom: 0.75rem;">
                    Exercising your right to opt out will immediately suppress your phone and email from all outreach.
                </p>
                <div class="opt-out-row">
                    <input type="text" id="optOutIdentifier" placeholder="Enter your email or 10-digit mobile number">
                    <button type="button" class="opt-out-btn" onclick="handleOptOut()">Withdraw Consent</button>
                </div>
                <div id="optOutStatus" style="font-size: 0.825rem; margin-top: 0.5rem;"></div>
            </section>
        </section>

        <footer class="portal-footer">
            <p>Administered under IT Act 2000 & TRAI TCCCPR 2018. Proactively aligned with DPDPA 2023. Academic matching cross-referenced against official university gazettes.</p>
        </footer>
    </main>

    <script>
        let currentLeadId = "";

        // Safe DOM updater preventing XSS vulnerabilities
        function setSafeText(elementId, text) {
            const el = document.getElementById(elementId);
            if (el) {
                el.textContent = text;
            }
        }

        async function handleRegistrationSubmit(event) {
            event.preventDefault();
            const btn = document.getElementById('submitBtn');
            const vCard = document.getElementById('verificationCard');
            const noticeText = document.getElementById('leadNoticeText');

            btn.disabled = true;
            btn.textContent = "Connecting to Backend API...";

            const payload = {
                full_name: document.getElementById('fullName').value.trim(),
                university: document.getElementById('university').value,
                college_name: document.getElementById('collegeName').value.trim(),
                course: document.getElementById('course').value,
                graduation_year: document.getElementById('graduationYear').value,
                email: document.getElementById('email').value.trim(),
                mobile_number: document.getElementById('mobileNumber').value.trim(),
                email_consent: document.getElementById('emailConsent').checked,
                phone_consent: document.getElementById('phoneConsent').checked,
                campaign_id: document.getElementById('campaignId').value
            };

            try {
                // Real FastAPI registration endpoint
                const response = await fetch('/api/register', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                });

                const data = await response.json();

                if (response.ok) {
                    currentLeadId = data.lead_id;

                    // Securely update DOM without innerHTML concatenation (Fixing XSS)
                    noticeText.textContent = "Thank you, " + payload.full_name + "! Your registration is recorded under Lead ID: " + data.lead_id + ". Please verify your contacts below:";
                    
                    if (data.dev_phone_otp) {
                        document.getElementById('otpCode').value = data.dev_phone_otp;
                    }
                    if (data.dev_email_token) {
                        const emailLink = document.getElementById('emailVerifyLink');
                        emailLink.href = "/verify-email?token=" + encodeURIComponent(data.dev_email_token);
                    }

                    vCard.style.display = "block";
                    btn.textContent = "Registration Submitted";
                    btn.disabled = true;
                    vCard.scrollIntoView({ behavior: 'smooth' });
                } else {
                    alert("Registration failed: " + (data.detail || "Server returned an error."));
                    btn.disabled = false;
                    btn.textContent = "Submit Voluntary Registration";
                }
            } catch (err) {
                alert("Network communication error with /api/register: " + err.message);
                btn.disabled = false;
                btn.textContent = "Submit Voluntary Registration";
            }
        }

        async function handleVerifyOtp() {
            const btn = document.getElementById('verifyOtpBtn');
            const otpVal = document.getElementById('otpCode').value.trim();
            const feedback = document.getElementById('otpFeedback');
            const pill = document.getElementById('phoneStatusPill');

            if (!currentLeadId) {
                feedback.textContent = "Please submit the registration form first.";
                feedback.style.color = "#dc2626";
                return;
            }
            if (!otpVal || otpVal.length !== 6) {
                feedback.textContent = "Please enter a valid 6-digit OTP code.";
                feedback.style.color = "#dc2626";
                return;
            }

            btn.disabled = true;
            btn.textContent = "Verifying...";

            try {
                const response = await fetch('/api/verify-otp', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ lead_id: currentLeadId, otp: otpVal })
                });

                const data = await response.json();
                if (response.ok) {
                    pill.className = "status-pill pill-verified";
                    pill.textContent = "Verified & Confirmed";
                    feedback.textContent = "Mobile OTP verified successfully! Your contact ownership is confirmed.";
                    feedback.style.color = "#15803d";
                    btn.textContent = "Verified";
                } else {
                    feedback.textContent = "OTP verification failed: " + (data.detail || "Invalid code.");
                    feedback.style.color = "#dc2626";
                    btn.disabled = false;
                    btn.textContent = "Verify Mobile OTP";
                }
            } catch (err) {
                feedback.textContent = "Verification request error: " + err.message;
                feedback.style.color = "#dc2626";
                btn.disabled = false;
                btn.textContent = "Verify Mobile OTP";
            }
        }

        async function handleOptOut() {
            const input = document.getElementById('optOutIdentifier');
            const status = document.getElementById('optOutStatus');
            const val = input.value.trim();

            if (!val) {
                status.textContent = "Please enter an email or phone number.";
                status.style.color = "#dc2626";
                return;
            }

            try {
                const response = await fetch('/api/opt-out', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ identifier: val, reason: "Student self-service opt-out" })
                });

                const data = await response.json();
                if (response.ok) {
                    status.textContent = data.message + " Suppressed: " + data.identifier_suppressed;
                    status.style.color = "#15803d";
                    input.value = "";
                } else {
                    status.textContent = "Failed to record opt-out: " + (data.detail || "Server error");
                    status.style.color = "#dc2626";
                }
            } catch (err) {
                status.textContent = "Opt-out error: " + err.message;
                status.style.color = "#dc2626";
            }
        }
    </script>
</body>
</html>
"""
