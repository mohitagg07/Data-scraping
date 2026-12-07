# Student Lead Research & Opt-In Acquisition

This repository contains public academic research tooling for Bengaluru City University (BCU) and Bangalore University (BU), plus a voluntary student-registration workflow for an online MBA counselling campaign.

## What this project does

- Maintains university, college and official academic-source references.
- Parses public university notices and academic PDFs for research purposes.
- Helps institutions, student coordinators and permitted community administrators circulate campaign-specific registration links and QR codes.
- Lets interested students submit their own details and choose email and phone/WhatsApp communications separately.
- Records contact source, consent, verification status and campaign attribution.
- Validates and exports only records that meet the configured source-permission, consent and verification checks.

## What this project does not do

- It does not scrape LinkedIn member profiles, Naukri resumes, private groups or logged-in directories.
- It does not infer student email addresses or mobile numbers from names, college affiliations or profile URLs.
- It does not treat a public academic list as a permission to collect personal contact details for MBA marketing.
- It does not treat syntax or number-format validation as proof of contact ownership.
- It does not treat a filename or arbitrary permission string as evidence of authorization.

LinkedIn's User Agreement prohibits crawlers, scripts, bots and other automated processes from scraping/copying profiles and other member data:
https://www.linkedin.com/legal/user-agreement

LinkedIn Lead Gen Forms are a user-submitted lead capture option. Creating, downloading and syncing forms requires the appropriate advertising-account and Page permissions. API access is separate and is not a profile-scraping API:
- https://www.linkedin.com/help/linkedin/answer/a423447/linkedin-lead-gen-forms-overview
- https://www.linkedin.com/help/linkedin/answer/a421620/permissions-for-lead-gen-forms
- https://learn.microsoft.com/en-us/linkedin/marketing/lead-sync/leadsync

Naukri's published terms say recruiters may download resumes subject to jobseeker consent and preferences. Resdex is presented as a recruiter resume-search product; access is not blanket permission to repurpose jobseeker contact details for an unrelated MBA-marketing campaign:
- https://my.naukri.com/StaticPages/guidelines
- https://www.naukri.com/recruit/resume-database-access-resdex

## No-paid-API acquisition channels

1. Ask college placement / department offices to circulate a campaign-specific link or QR code to appropriate final-year and recent-graduate cohorts.
2. Ask student coordinators, alumni groups and student clubs to share the link voluntarily.
3. Publish clear course information in communities where educational announcements are allowed.
4. Use institution-approved registration or lead exports only where the documented permission covers MBA marketing and sharing with the named client.
5. Use source-specific campaign identifiers to measure which distribution channels generate actual registrations.

Public academic notices may help identify relevant programmes and cohorts. They rarely provide a complete student contact directory, and they do not establish MBA interest or marketing consent.

## Contact verification levels

- `format_checked`: syntax and/or numbering-plan checks only.
- `email_owner_verified`: student completed a single-use verification link sent to the email.
- `phone_owner_verified`: student completed a real OTP or another explicitly documented owner-confirmation process.
- `pending_verification_unverified`: no genuine external confirmation has occurred.
- `consent_not_granted`: this channel must not be used for promotional communication.

Without a real external delivery provider, the app must leave the channel pending/unverified. Development tokens must never be exposed in production responses.

## External import requirements

External files are fail-closed. A local `inputs/source_manifest.json` entry must contain:
- `is_authorized: true`
- a permission reference and a separate evidence reference
- `allowed_use` containing `mba_marketing`
- `share_with_client: true`
- reviewer identity and review date

Each imported row must also include affirmative consent for both channels, confirmed email and phone verification statuses, consent timestamp, consent-text version and a consent-record reference. A free-text permission string alone is insufficient.

See:
- [Student lead acquisition operating guide](docs/STUDENT_LEAD_ACQUISITION.md)
- [Source manifest example](inputs/source_manifest.example.json)

## Setup (Windows)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Set a long random `ADMIN_API_KEY` and the required SMTP settings in `.env`. Never commit `.env`, API keys, student contact exports, SQLite databases, permission documents or production contact datasets.

Run tests:

```powershell
py -m unittest discover -s tests -v
```

Run the registration app locally:

```powershell
py -m uvicorn lead_acquisition.app:app --host 127.0.0.1 --port 8000 --reload
```

Open `http://127.0.0.1:8000/register`. Do not publish a student-facing QR code until the app has been deployed on the correct HTTPS domain and the MBA provider, awarding university, recognition, mode of delivery, fees and eligibility have been independently confirmed.

## India communications and privacy references

- TRAI advice to senders: https://trai.gov.in/advice-to-senders
- DPDP Act commencement notification, G.S.R. 843(E), 13 November 2025: https://egazette.gov.in/WriteReadData/2025/267647.pdf

TRAI's sender guidance describes Principal Entity registration, registered headers, registered content templates and applicable consent registration/acquisition for commercial communications. Confirm the live requirements with the responsible telecom provider before running campaigns.

The DPDP Act has staggered commencement. The notification schedules the main processing provisions in Sections 3–17 to commence eighteen months after 13 November 2025, i.e. 13 May 2027. The system is designed to prepare for those requirements; do not describe this repository as legally compliant solely because consent fields exist. Obtain legal review of the actual campaign and data-sharing arrangement.

## Repository hygiene

- Generated research outputs belong in local, ignored `output/` folders, not Git.
- Student contact exports, databases, permission evidence and manifests belong outside Git and must be access-controlled.
- If personal data has been committed to a public repository, deleting it from the current branch is not enough. Previous commits, forks, caches and clones may retain copies. Make the repository private and perform a coordinated history rewrite.
