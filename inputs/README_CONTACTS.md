# Authorised contact imports

This folder contains a blank template only. It is not a source of leads.

The canonical academic crawler intentionally does not extract individual student names, personal email addresses, mobile numbers, roll numbers or individual result records from public websites/PDFs.

A contact CSV can be imported only when the source has documented rights for MBA marketing and sharing with the named client. Every record must include:
- full name and explicit education attributes;
- the actual email/mobile value supplied by the person or authorised source;
- affirmative MBA-marketing consent;
- separate email and phone consent;
- consent capture timestamp, consent wording/version and evidence reference;
- source provenance and record ID where provided.

The source registry separately requires explicit authorisation, MBA-marketing purpose, client-sharing permission, permission reference, evidence reference, reviewer and review date.

Do not fill this template using scraped LinkedIn profiles, Naukri resumes, private student groups, leaked spreadsheets or public lists that were not provided for this marketing purpose. Do not generate or guess missing emails/mobile numbers.

Run an authorised CSV import with:

```powershell
py -m prospect_engine.cli --registry config/source_registry.json --base-dir . --output-dir output/prospect_engine
```

The engine normalises contacts, rejects generic institutional mailboxes, detects exact matches, quarantines identity conflicts, updates an existing record rather than duplicating it, and checks the local suppression ledger on every refresh.
