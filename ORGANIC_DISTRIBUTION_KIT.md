# Online MBA Organic Lead Generation Distribution Kit (Zero Budget)

**Target Programme:** 2-Year Flexible Online MBA  
**Indicative Fee:** ~₹2,00,000  
**Target Audience:** Final-year undergraduate students and recent graduates (B.Com, BBA, BCA, B.Sc, BA, B.Tech) in Bengaluru & Karnataka  
**Lead Milestone Goal:** First 20 genuine, voluntary opt-in leads (scaling to 5,000–6,000)  
**Primary Registration URL:** `https://your-domain.com/register?campaign=ONLINE_MBA_ORGANIC` (or local/self-hosted `online_mba_registration.html`)  
**QR Code Asset:** [`online_mba_registration_qr.svg`](file:///c:/Users/mohit/Desktop/BCU_BU_Research_Scraper/output/v10_7/online_mba_registration_qr.svg)

---

## 1. Core Positioning & Ethical Compliance Guardrails

> [!IMPORTANT]
> **Strict Ethical & Legal Guidelines:**
> - **Zero Scraping:** Do not scrape private LinkedIn profiles, crawl Instagram followers, or harvest mobile numbers from WhatsApp/Telegram groups.
> - **Truth in Advertising:** Do not promise fake scholarships, 100% placement guarantees, or unauthorized university accreditations. State the fee (~₹2,00,000) and program structure transparently.
> - **Voluntary Opt-In:** Every lead must independently visit the registration page, fill their 5 fields, and check the communication consent boxes.

---

## 2. Channel-Wise Organic Copywriting Templates

### A. LinkedIn Organic Posts (For Personal Profile, Alumni Groups & Education Groups)

#### Template 1: For Final Year Students Weighing Job vs Higher Studies
```markdown
Thinking about your next step after B.Com, BBA, BCA, or B.Sc?

Many graduates feel caught between:
1. Starting an entry-level job right away, OR
2. Taking a 2-year career break for a regular on-campus MBA.

An Online MBA bridges that exact gap. It allows you to build real work experience and an income while earning a full-fledged master's degree with flexible learning schedules.

Key Programme Details:
- Duration: 2 Years (Fully Flexible Online Learning)
- Target: Graduating 2025/2026 batches & working professionals
- Investment: ~₹2,00,000 total programme fee (flexible payment schedules available)
- Core Focus: Management Fundamentals, Business Analytics, Finance & Marketing Leadership

If you want to review the complete syllabus, eligibility criteria, and fee installment details, connect directly with our academic counseling team:

👉 Register for Course Counseling here: [Insert Registration URL / Link in Bio]
(Or scan the QR code in the image below)

#OnlineMBA #CareerGrowth #BComGraduates #BBAGraduates #HigherEducation #MBAAspirants #BengaluruStudents
```

#### Template 2: ROI & Career Focus for Working Graduates
```markdown
Is an Online MBA worth the investment in 2026?

For graduates aiming to accelerate from junior roles into managerial positions, an Online MBA offers:
- Study without leaving your current job or city
- Practical business curriculum tailored for modern tech and corporate industries
- Accessible fee (~₹2 Lakhs) compared to exorbitant on-campus tuition

We are hosting free one-on-one academic counseling sessions for final-year students (2025/2026 passing out).

Interested in exploring specializations and curriculum? Register your interest here:
🔗 [Insert Registration URL]

#MBA #OnlineLearning #BCA #BSc #CareerAdvice #Bengaluru
```

---

### B. Instagram Posts, Carousels & Stories

#### Post Caption (Carousel: "Job vs Regular MBA vs Online MBA"):
```markdown
Graduating in 2025 or 2026? Here’s what you need to know about pursuing an Online MBA:

Slide 1: Why an Online MBA? (Work + Study simultaneously)
Slide 2: Estimated Fee: ~₹2,00,000 total investment
Slide 3: Specializations in Finance, Marketing, Analytics, and Operations
Slide 4: Who is eligible? Any Bachelor's graduate (B.Com, BBA, BCA, B.Sc, BA)

Curious about how an Online MBA fits your career goals? 
Speak with an academic counselor to get full curriculum and admission details.

🔗 Click the link in bio to register for counseling!
(Link: [Insert Shortlink])

#OnlineMBA #Graduation2026 #BangaloreColleges #CommerceStudents #DegreeCollege #MBAJourney
```

#### Story 1 (Interactive Poll):
- **Sticker Question:** Planning for an MBA after your Bachelor's?
  - Option A: Yes, exploring options!
  - Option B: Still deciding
- **Follow-up Story with Link Sticker:**
  - "Get complete details on the 2-Year Online MBA (~₹2L fee & flexible schedules). Tap to connect with an advisor! 👇"
  - [Link Sticker pointing to Registration URL]

---

### C. College Student Communities & WhatsApp / Telegram Career Channels

*(Use only in groups where educational course announcements and career guidance are explicitly permitted by group admins)*

```markdown
🎓 *Attention Final Year & Graduating Students (B.Com, BBA, BCA, B.Sc, BA)*

If you are planning your higher education while starting your career, here is an update regarding admissions counseling for the **2-Year Online MBA Programme**:

📌 **Key Highlights:**
- **Mode:** 100% Online with recorded & live weekend sessions
- **Eligibility:** Final year students (2025/2026) and recent graduates from recognized universities
- **Indicative Fee:** ~₹2,00,000 (with installment assistance)
- **Specializations:** Business Analytics, Finance, Marketing, Human Resources

To receive the verified curriculum syllabus, admission eligibility check, and fee breakdown, register your details directly through our official counseling form:

👉 **Registration Link:** [Insert Registration URL]
*(Takes under 60 seconds — Name, Email, Mobile, College & Passing Year)*

*Note: Your details will be used strictly for course counseling under the DPDP Act 2023.*
```

---

### D. Facebook Student Groups & Discussion Forums (e.g., Reddit r/bangalore, Quora)

#### Discussion / Value-First Contribution:
- **Title:** "Navigating Online MBA Options in Bengaluru for Fresh Graduates (Cost vs ROI Breakdown)"
- **Core Content:** Share an honest breakdown of pursuing an Online MBA (~₹2 Lakhs) versus on-campus tier-3 colleges (~₹8-12 Lakhs). Highlight flexibility, self-paced learning, and the importance of choosing a degree that fits working life.
- **Footer Call to Action:** "If you want the official course brochure, eligibility criteria, and fee schedule for the upcoming batch, feel free to fill out the student counseling inquiry form here: [Insert Link]."

---

## 3. Practical Steps to Secure the First 20 Pilot Leads

1. **Host the Registration Page:**
   - Run `python -m lead_acquisition.app` (FastAPI on port 8000) or deploy `output/v10_7/online_mba_registration.html` on GitHub Pages / Vercel for free.
2. **Distribute Across Your Personal Networks:**
   - Post Template 1 on your personal LinkedIn profile.
   - Share the WhatsApp copy with 5–10 college alumni contacts or class representative groups where permitted.
   - Print or post the QR code on college bulletin boards or WhatsApp status updates.
3. **Daily Tracking:**
   - Check registered leads in `data/leads.db`.
   - Once genuine registrations come in, run `python bcu_bu_v10_7_pipeline.py` to verify and export them to `output/v10_7/client_leads.csv`.
4. **Scale to 5,000–6,000 Leads:**
   - Partner with College Training & Placement Officers (TPOs) across the 385 affiliated BNU/BCU colleges using our structured TPO outreach kit.
   - Host free informational career webinars on "Career Pathways after Graduation" where students register to attend.
