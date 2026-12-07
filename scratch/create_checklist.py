import csv
from pathlib import Path

outpath = Path("output/contact_source_forensics/supplier_due_diligence_checklist.csv")
headers = [
    "question_number",
    "category",
    "due_diligence_question",
    "required_evidence_or_documentation",
    "acceptable_compliant_answer_criteria",
    "disqualifying_red_flag_response",
    "dpdp_act_2023_statutory_relevance"
]

rows = [
    [
        "Q01",
        "Data Origin & Provenance",
        "What is the original primary source of each individual contact field (Student Name, College Name, Mobile Number, Email ID, Programme)?",
        "Written chain of custody identifying the originating entity (e.g. university exam board, college admission portal, opt-in career fair form).",
        "Supplier explicitly names the primary collector, system of entry, and provides documentary evidence of how each field was created.",
        "Vague assertions such as 'sourced from official channels', 'collected through educational seminars', or refusing to disclose the upstream origin.",
        "Section 6(1): Data Fiduciary must prove that personal data was collected under valid notice specifying purpose and processing scope."
    ],
    [
        "Q02",
        "Collection Methodology",
        "How exactly were the college affiliation, email address, and mobile phone fields collected from the individual students?",
        "Copy of the original intake form, registration page UI, or API data integration specification showing student entry.",
        "Data was entered directly and voluntarily by the student on an authenticated form with explicit purpose disclosure.",
        "Data was scraped from unprotected web directories, bought from third-party telemarketers, or extracted from hacked/leaked admission portals.",
        "Section 4 & Section 6: Personal data must not be processed without lawful consent or legitimate use defined by law."
    ],
    [
        "Q03",
        "Data Freshness & Recency",
        "What is the exact initial collection date, and when was each record last verified or updated against active telecom/academic registries?",
        "Timestamped database logs, batch verification receipts, or timestamped update records.",
        "Records were collected within the current academic cycle (< 6 months) and re-verified within the last 30 days.",
        "Data is from previous academic years (e.g. 2022-2023), static unrefreshed spreadsheets, or vendor cannot provide collection timestamps.",
        "Section 8(3): Data Fiduciary must ensure personal data processed is accurate, complete, and consistent when used to make decisions affecting the data principal."
    ],
    [
        "Q04",
        "Contact Verification Protocol",
        "How are email deliverability and mobile phone subscriber ownership verified before records are packaged for distribution?",
        "SMTP handshake logs, MX record validation audit, and carrier HLR (Home Location Register) ping / OTP verification receipts.",
        "Automated 3-layer validation: RFC syntax, real-time MX/SMTP ping without hard bounce, and telecom carrier active status check.",
        "Only basic regex formatting check performed ('it is 10 digits'); no live telecom or email server ping conducted.",
        "TRAI TCCCPR Regulation 2018 & DPDP Act: Commercial communications to invalid/reassigned numbers violate telemarketing laws."
    ],
    [
        "Q05",
        "Deliverability & Working Ratio",
        "What is the independently measured and contractually guaranteed proportion of records with working email addresses and active phone lines?",
        "Independent audit sample report from third-party verification tools (e.g. NeverBounce, ZeroBounce, Telecom API).",
        "Contractual guarantee of >= 90% active mobile connectivity and >= 95% email deliverability.",
        "Vague marketing claims of '100% genuine' or '90% accuracy' without contractual SLA or audit reports.",
        "Commercial SLA protection against wasted telemarketing overhead and reputation damage."
    ],
    [
        "Q06",
        "Duplicate & Mismatch Metrics",
        "What is the measured duplicate rate and identity mismatch rate (e.g. multiple names sharing one phone or email address)?",
        "Deduplication algorithm report, cross-tabulation of email-to-name and phone-to-name cardinality.",
        "Zero duplicate phone numbers; zero duplicate emails across different student names (< 1% shared family threshold).",
        "Multiple unrelated students mapped to a single mobile number (e.g. cyber cafe, college agent, or admission consultant phone number).",
        "Section 8(3): Prevention of identity collision and erroneous targeting of third parties."
    ],
    [
        "Q07",
        "Onward Sharing Authority",
        "Is the supplier legally authorized to sell, license, or share these student personal contacts for third-party commercial educational-course marketing?",
        "Executed Data Transfer Agreement, student privacy notice containing third-party sharing disclosures, or institutional distribution license.",
        "Explicit legal grant authorizing the supplier to sub-license or share the contact data with commercial educational partners.",
        "Supplier operates as an unregistered broker without legal entity standing, contracts, or onward-transfer rights.",
        "Section 6 & Section 9: Unlicensed onward transfer of personal data constitutes illegal data trafficking with severe statutory penalties."
    ],
    [
        "Q08",
        "Consent & Notice Basis",
        "What specific consent language, privacy notice, or statutory permission basis supports commercial marketing of external courses to these students?",
        "Exact verbatim copy of the consent notice presented to the student, including the opt-in checkbox text and timestamped consent log.",
        "Student consented to: 'I agree to receive promotional communications and course offers from educational partners via Call/SMS/Email/WhatsApp'.",
        "No consent captured; or consent was bundled, pre-ticked, or hidden inside unrelated academic examination terms.",
        "Section 6(1) & 6(2): Consent must be free, specific, informed, unconditional, and unambiguous with clear affirmative action."
    ],
    [
        "Q09",
        "Legal Warranty of Provenance",
        "Can the supplier provide a formal, written legal warranty of data provenance and permitted use in a binding commercial agreement?",
        "Executed Master Services Agreement (MSA) with explicit Data Protection and Indemnification clauses.",
        "Supplier signs a written warranty certifying that data was lawfully collected, does not infringe third-party rights, and indemnifies the buyer.",
        "Supplier refuses to sign written contracts, operates solely over WhatsApp/cash/UPI, or offers 'as-is' data without warranties.",
        "Essential legal shielding under Indian Contract Act and DPDP Act to avoid vicarious liability."
    ],
    [
        "Q10",
        "Sampling, Replacement & Refund Terms",
        "What are the contractual terms for pre-purchase data sampling, defective record replacement, and financial refunds for bounce rates above threshold?",
        "Written refund and replacement policy document / SLA schedule.",
        "Free random sample for client verification; 1:1 replacement or pro-rata credit/refund for any invalid, bounced, or unconsented record > 5%.",
        "No refunds under any circumstances; sample given only from hand-picked rows; no replacement for dead numbers.",
        "Standard commercial quality assurance and risk mitigation."
    ],
    [
        "Q11",
        "Data Retention & Processor Sharing",
        "May the buyer retain the dataset indefinitely, store it in enterprise CRMs, and share it with designated marketing automation processors?",
        "Data Processing Addendum (DPA) explicitly authorizing transfer to buyer CRM (e.g. Salesforce, HubSpot) and telecalling partners.",
        "Clear authorization for the buyer and its authorized data processors to process the data for the duration of the educational recruitment campaign.",
        "Unclear licensing terms, multi-user restrictions, or claims that buyer cannot import data into cloud marketing platforms.",
        "Section 8(1) & 8(2): Data Fiduciary responsibility over Data Processors engaged for marketing automation."
    ],
    [
        "Q12",
        "Opt-Out, Suppression & Deletion",
        "What technical mechanisms exist for handling student opt-out requests, Do-Not-Call (DND) suppression, and statutory deletion notices?",
        "API endpoint or weekly suppression list sync; documented opt-out mechanism; procedure for notifying all downstream buyers of deletions.",
        "Supplier maintains an active global suppression list, respects TRAI National Customer Preference Register (NCPR), and propagates opt-outs.",
        "Supplier has no suppression mechanism, does not track opt-outs, and cannot process Section 12 data subject deletion requests.",
        "Section 6(4) & Section 12: Data principal has absolute statutory right to withdraw consent and demand erasure of personal data."
    ]
]

with open(outpath, "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.writer(f)
    writer.writerow(headers)
    writer.writerows(rows)

print("Wrote:", outpath, "with", len(rows), "records")
