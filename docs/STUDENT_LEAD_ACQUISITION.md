# Student lead acquisition: operating guide

## Objective

Build a dependable pool of prospective MBA students who:
1. provide their own personal email and mobile number;
2. explicitly choose the communication channel(s) they want;
3. complete genuine contact-ownership confirmation for each channel used; and
4. understand the stated purpose and any sharing with the named client.

This is an operations guide, not a profile-scraping design.

## Zero-paid-API acquisition methods

### 1. Institution-approved circulation
- Identify the relevant programme coordinator, department office or placement office.
- Request permission to distribute a campaign-specific registration link to suitable final-year and recent-graduate cohorts.
- Prefer asking the institution to circulate the link rather than requesting a raw contact spreadsheet.
- Create a distinct campaign ID for each college or institution cluster.

### 2. Student coordinators and ambassadors
- Invite voluntary student coordinators to share the link in their own permitted academic groups.
- Give each coordinator a unique campaign link or QR code.
- Do not scrape group member lists or export private-group contact details.

### 3. Organic student communities
- Publish transparent course information only in groups where education/career announcements are permitted.
- State the provider, awarding university, degree name, recognition, online/offline mode, fee, eligibility and relevant terms accurately.
- Link to the registration page; do not copy the contact details of commenters or community members.

### 4. LinkedIn
- Do not automate profile scraping, browser automation, contact extraction or member-list downloads. LinkedIn's User Agreement prohibits scraping/copying member data.
- Use Lead Gen Forms where the campaign owner has the appropriate account/Page permissions and users submit their own information.
- Lead Sync API access is separately permissioned; it is not a search or profile-scraping API.
- Do not budget on the assumption that Lead Gen Forms are free. They are a paid advertising product in ordinary campaign use.

### 5. Naukri
- Do not scrape Resdex resumes or repurpose recruiter-only candidate contact information for MBA promotion.
- Naukri says resume downloads are subject to jobseeker consent and preferences. Recruitment access is not blanket marketing permission.

### 6. Existing datasets and vendor exports
Before import, document:
- the original provider and exact acquisition source;
- when/how the student supplied their contact details;
- whether MBA marketing is within the stated purpose;
- separate permission for email and phone/WhatsApp;
- whether the data can be shared with the named client;
- retention, opt-out and deletion terms.

Labels such as `deliverable`, `verified` or `valid` from a vendor are not evidence of student consent or permission to repurpose the data.

## What can be automated for free

- Public academic programme and institution research.
- Campaign-specific registration URLs / QR codes.
- Student form submissions and source attribution.
- Duplicate detection and suppression checks.
- Email syntax and DNS/MX checks.
- Email verification links sent from an existing properly configured SMTP account.
- Validation of imported source manifests and record-level permission fields.
- Reporting and CSV exports of eligible leads.

## What cannot be truthfully verified without an interaction

A Python library can check whether an Indian mobile number is in a plausible numbering range. It cannot prove that the number is active or belongs to the student. DNS/MX checks do not prove that a mailbox exists or belongs to the named person.

To verify email ownership, a student must open a single-use verification link sent to that mailbox. To verify a mobile number, the student must complete an actual OTP or another reliable owner-confirmation procedure. If the workflow will not send SMS/OTP or involve a student-initiated confirmation, the phone must remain marked self-reported/unverified.

## Release gate

For a student lead to enter a client marketing export, retain:
- exact source reference and acquisition date;
- permission reference and restricted evidence reference;
- allowed purpose explicitly including MBA marketing;
- explicit right to share with the named client;
- separate email and phone consent;
- email and phone ownership-verification states;
- consent timestamp and wording/version;
- suppression / opt-out status.

Do not loosen the export gate simply to increase lead counts.

## Suggested operating sequence

1. Verify the MBA offering facts before publishing any promotion.
2. Create a unique campaign link for each institution or channel.
3. Obtain circulation permission from each institution or community administrator.
4. Ask coordinators to share the link; do not request their class lists.
5. Track submissions and conversion by campaign.
6. Verify email ownership and, where applicable, phone ownership.
7. Quarantine records whose source, permission, consent or verification is incomplete.
8. Suppress opt-outs and honour erasure requests.
9. Export only eligible records.
10. Prioritize channels that generate genuine student registrations.

## References

- LinkedIn User Agreement: https://www.linkedin.com/legal/user-agreement
- LinkedIn Lead Gen Forms: https://www.linkedin.com/help/linkedin/answer/a423447/linkedin-lead-gen-forms-overview
- LinkedIn Lead Sync API: https://learn.microsoft.com/en-us/linkedin/marketing/lead-sync/leadsync
- Naukri recruiter guidance: https://my.naukri.com/StaticPages/guidelines
- TRAI advice to senders: https://trai.gov.in/advice-to-senders
- DPDP commencement notification: https://egazette.gov.in/WriteReadData/2025/267647.pdf
