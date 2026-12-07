# Authorized contact enrichment only

This utility does not search the web or scrape LinkedIn. It can join the sample academic records with contacts only from a source you are authorised to use, such as student opt-in registrations or an institution-authorised placement/alumni export.

## Required input

1. Copy `authorized_contacts_template.csv` to `authorized_contacts.csv`.
2. Populate it only with real contacts from a suitable authorised source.
3. Preserve the source and permission details for every contact row.

Required columns:
- `student_name`, `university`, `programme`
- `mobile_number`, `email_id`
- `contact_source`, `permission_basis`, `permission_reference`, `allowed_use`, `consent_status`

`college_name`, `contact_source_url`, and `permission_expiry` are recommended where available.

Allowed permission_basis values:
- `student_opt_in`
- `institution_authorized`
- `licensed_provider`

`consent_status` should be `granted`, `authorized`, or `licensed` as appropriate. A permission reference must point to a real consent record, contract, authorization, or licence—not an invented label.

## Run

```bat
run_authorized_enrichment.bat
```

Matching uses normalized name + university + programme and requires a unique match on both sides. If the academic record's college is known and the contact file also has a college, they must match. Ambiguous matches are not attached.

A phone format check does not establish ownership; an email syntax check does not establish deliverability. The resulting fields will say this explicitly.
