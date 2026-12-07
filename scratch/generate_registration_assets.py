import os
import qrcode
import qrcode.image.svg
import io
import pandas as pd

OUTPUT_V10_7 = r"c:\Users\mohit\Desktop\BCU_BU_Research_Scraper\output\v10_7"
ROOT_DIR = r"c:\Users\mohit\Desktop\BCU_BU_Research_Scraper"
COLLEGE_MASTER = r"c:\Users\mohit\Desktop\BCU_BU_Research_Scraper\clean_bachelors_master.csv"

os.makedirs(OUTPUT_V10_7, exist_ok=True)

# 1. Generate QR Code for Online MBA Registration
# Default URL can point to localhost:8000/register or public registration URL
REG_URL = "http://localhost:8000/register?campaign=ONLINE_MBA_ORGANIC"

factory = qrcode.image.svg.SvgPathImage
img = qrcode.make(REG_URL, image_factory=factory, box_size=10)
stream = io.BytesIO()
img.save(stream)
svg_content = stream.getvalue().decode("utf-8")

qr_out_1 = os.path.join(OUTPUT_V10_7, "online_mba_registration_qr.svg")
qr_out_2 = os.path.join(ROOT_DIR, "online_mba_registration_qr.svg")

with open(qr_out_1, "w", encoding="utf-8") as f:
    f.write(svg_content)
with open(qr_out_2, "w", encoding="utf-8") as f:
    f.write(svg_content)

print(f"Generated QR Code: {qr_out_1}")

# 2. Extract college list for autocomplete
colleges = []
if os.path.exists(COLLEGE_MASTER):
    df_col = pd.read_csv(COLLEGE_MASTER, usecols=["college_name"])
    colleges = sorted([str(c).strip() for c in df_col["college_name"].dropna().unique() if str(c).strip()])

options_html = "\n".join(f'      <option value="{c}">' for c in colleges[:250])

# 3. Create Standalone Mobile-Friendly HTML Registration Page
html_page = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Online MBA Programme Counseling | Student Voluntary Registration</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
  <style>
    :root {{
      --primary: #1e3a8a;
      --primary-hover: #1e40af;
      --accent: #2563eb;
      --text: #0f172a;
      --text-muted: #475569;
      --bg: #f8fafc;
      --card-bg: #ffffff;
      --border: #e2e8f0;
      --success: #15803d;
      --success-bg: #f0fdf4;
      --error: #b91c1c;
      --error-bg: #fef2f2;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
      padding: 1.5rem 1rem;
      min-height: 100vh;
      display: flex;
      justify-content: center;
      align-items: center;
    }}
    .reg-card {{
      background: var(--card-bg);
      max-width: 600px;
      width: 100%;
      border-radius: 14px;
      border: 1px solid var(--border);
      box-shadow: 0 10px 25px -5px rgba(0,0,0,0.06), 0 8px 10px -6px rgba(0,0,0,0.03);
      overflow: hidden;
    }}
    .header {{
      background: linear-gradient(135deg, #1e3a8a 0%, #2563eb 100%);
      color: #ffffff;
      padding: 2rem 1.75rem;
      text-align: center;
    }}
    .badge {{
      display: inline-block;
      background: rgba(255,255,255,0.18);
      color: #ffffff;
      padding: 0.3rem 0.8rem;
      border-radius: 9999px;
      font-size: 0.75rem;
      font-weight: 600;
      letter-spacing: 0.05em;
      text-transform: uppercase;
      margin-bottom: 0.75rem;
    }}
    .header h1 {{
      font-size: 1.6rem;
      font-weight: 700;
      margin-bottom: 0.4rem;
      line-height: 1.25;
    }}
    .header p {{
      color: #e0e7ff;
      font-size: 0.925rem;
    }}
    .program-specs {{
      background: #eff6ff;
      border-bottom: 1px solid #dbeafe;
      padding: 0.9rem 1.5rem;
      font-size: 0.85rem;
      color: #1e40af;
      display: flex;
      justify-content: space-around;
      text-align: center;
      font-weight: 500;
    }}
    .form-body {{
      padding: 1.75rem 1.75rem;
    }}
    .form-group {{
      margin-bottom: 1.15rem;
    }}
    label {{
      display: block;
      font-size: 0.875rem;
      font-weight: 600;
      color: #334155;
      margin-bottom: 0.35rem;
    }}
    input[type="text"], input[type="email"], input[type="tel"], select {{
      width: 100%;
      padding: 0.75rem 0.9rem;
      border: 1px solid var(--border);
      border-radius: 8px;
      font-size: 0.95rem;
      color: var(--text);
      background: #ffffff;
      transition: border-color 0.15s ease, box-shadow 0.15s ease;
    }}
    input:focus, select:focus {{
      outline: none;
      border-color: var(--accent);
      box-shadow: 0 0 0 3px rgba(37,99,235,0.15);
    }}
    .privacy-box {{
      background: #f8fafc;
      border: 1px solid #e2e8f0;
      border-radius: 8px;
      padding: 0.85rem;
      font-size: 0.78rem;
      color: var(--text-muted);
      margin: 1.25rem 0;
      line-height: 1.45;
    }}
    .consent-group {{
      background: #fdf2f8;
      border: 1px solid #fbcfe8;
      border-radius: 8px;
      padding: 1rem;
      margin-bottom: 1.25rem;
    }}
    .checkbox-item {{
      display: flex;
      align-items: flex-start;
      gap: 0.65rem;
      margin-bottom: 0.65rem;
      font-size: 0.825rem;
      color: #701a75;
    }}
    .checkbox-item:last-child {{ margin-bottom: 0; }}
    .checkbox-item input[type="checkbox"] {{
      margin-top: 0.2rem;
      width: 16px;
      height: 16px;
      cursor: pointer;
    }}
    .submit-btn {{
      display: block;
      width: 100%;
      padding: 0.85rem;
      background: var(--primary);
      color: #ffffff;
      border: none;
      border-radius: 8px;
      font-size: 1rem;
      font-weight: 600;
      cursor: pointer;
      transition: background 0.2s ease;
    }}
    .submit-btn:hover {{ background: var(--primary-hover); }}
    .submit-btn:disabled {{ opacity: 0.6; cursor: not-allowed; }}
    #statusMsg {{
      margin-top: 1rem;
      padding: 0.85rem;
      border-radius: 8px;
      font-size: 0.875rem;
      display: none;
    }}
  </style>
</head>
<body>
  <main class="reg-card">
    <div class="header">
      <span class="badge">Official Course Inquiry Portal</span>
      <h1>Online MBA Programme Counseling</h1>
      <p>For Final-Year &amp; Graduating Bachelor's Students (B.Com, BBA, BCA, B.Sc, BA)</p>
    </div>

    <div class="program-specs">
      <span>Duration: <strong>2 Years Flexible</strong></span>
      <span>Estimated Fee: <strong>~₹2,00,000</strong></span>
      <span>Learning: <strong>100% Online</strong></span>
    </div>

    <div class="form-body">
      <form id="regForm" onsubmit="handleRegistration(event)">
        <input type="hidden" id="campaign_id" name="campaign_id" value="ONLINE_MBA_ORGANIC">

        <div class="form-group">
          <label for="full_name">Student Full Name *</label>
          <input type="text" id="full_name" required placeholder="As per academic records (e.g. Ramesh Kumar)">
        </div>

        <div class="form-group">
          <label for="email">Personal Email Address *</label>
          <input type="email" id="email" required placeholder="e.g. student@gmail.com">
        </div>

        <div class="form-group">
          <label for="mobile_number">Mobile Number (WhatsApp Active) *</label>
          <input type="tel" id="mobile_number" required placeholder="10-digit Indian Mobile (e.g. 9876543210)" pattern="[6-9][0-9]{{9}}">
        </div>

        <div class="form-group">
          <label for="college_name">College Name *</label>
          <input type="text" id="college_name" list="college_options" required placeholder="Type or select college name...">
          <datalist id="college_options">
{options_html}
          </datalist>
        </div>

        <div class="form-group">
          <label for="graduation_year">Passing Year *</label>
          <select id="graduation_year" required>
            <option value="2026" selected>2026 (Final Year / Passing Out)</option>
            <option value="2025">2025 (Recent Graduate)</option>
            <option value="2027">2027 (Pre-Final Year)</option>
            <option value="2024">2024 (Alumni)</option>
          </select>
        </div>

        <div class="privacy-box">
          <strong>Statutory Notice under the Digital Personal Data Protection (DPDP) Act, 2023:</strong><br>
          Your personal contact details are collected voluntarily and solely for Online MBA curriculum inquiries, fee payment options, and admission counseling. We strictly prohibit unauthorized onward sharing or selling of your data. You may withdraw consent at any time.
        </div>

        <div class="consent-group">
          <div class="checkbox-item">
            <input type="checkbox" id="email_consent">
            <label for="email_consent">
              I explicitly consent to receive Online MBA course curriculum, fee structure details (~₹2,00,000), and admission schedules via <strong>Email</strong>.
            </label>
          </div>

          <div class="checkbox-item">
            <input type="checkbox" id="phone_consent">
            <label for="phone_consent">
              I explicitly consent to receive academic counseling calls, SMS updates, and <strong>WhatsApp notifications</strong> regarding this Online MBA programme.
            </label>
          </div>
        </div>

        <button type="submit" class="submit-btn" id="submitBtn">Submit Voluntary Registration</button>
        <div id="statusMsg"></div>
      </form>
    </div>
  </main>

  <script>
    async function handleRegistration(e) {{
      e.preventDefault();
      const btn = document.getElementById('submitBtn');
      const msg = document.getElementById('statusMsg');
      btn.disabled = true;
      btn.innerText = 'Submitting Registration...';

      const payload = {{
        full_name: document.getElementById('full_name').value.trim(),
        university: 'Bengaluru Undergraduate',
        college_name: document.getElementById('college_name').value.trim(),
        course: 'Bachelor Graduate',
        graduation_year: document.getElementById('graduation_year').value,
        email: document.getElementById('email').value.trim(),
        mobile_number: document.getElementById('mobile_number').value.trim(),
        course_interest: 'Online MBA Programme',
        email_consent: document.getElementById('email_consent').checked,
        phone_consent: document.getElementById('phone_consent').checked,
        campaign_id: document.getElementById('campaign_id').value
      }};

      try {{
        const resp = await fetch('/api/register', {{
          method: 'POST',
          headers: {{ 'Content-Type': 'application/json' }},
          body: JSON.stringify(payload)
        }});
        const data = await resp.json();
        if (resp.ok) {{
          btn.disabled = true;
          btn.innerText = 'Registration Submitted (Lead ID: ' + data.lead_id + ')';
          msg.style.display = 'block';
          msg.style.background = 'var(--success-bg)';
          msg.style.color = 'var(--success)';
          msg.style.border = '1px solid #bbf7d0';
          msg.innerHTML = '<strong>Registration Successful!</strong> Lead ID: <code>' + data.lead_id + '</code>. ' + (data.verification_notice || 'Our academic advisor will reach out to discuss the Online MBA syllabus and fee structure.');
        }} else {{
          btn.disabled = false;
          btn.innerText = 'Submit Voluntary Registration';
          msg.style.display = 'block';
          msg.style.background = 'var(--error-bg)';
          msg.style.color = 'var(--error)';
          msg.style.border = '1px solid #fecaca';
          msg.innerText = 'Error: ' + (data.detail || 'Registration failed. Please check your entries.');
        }}
      }} catch (err) {{
        btn.disabled = false;
        btn.innerText = 'Submit Voluntary Registration';
        msg.style.display = 'block';
        msg.style.background = 'var(--error-bg)';
        msg.style.color = 'var(--error)';
        msg.style.border = '1px solid #fecaca';
        msg.innerText = 'Network error: Please ensure the lead server is active (' + err.message + ')';
      }}
    }}
  </script>
</body>
</html>
"""

html_out_1 = os.path.join(OUTPUT_V10_7, "online_mba_registration.html")
html_out_2 = os.path.join(ROOT_DIR, "online_mba_registration.html")

with open(html_out_1, "w", encoding="utf-8") as f:
    f.write(html_page)
with open(html_out_2, "w", encoding="utf-8") as f:
    f.write(html_page)

print(f"Generated Registration Page: {html_out_1}")
