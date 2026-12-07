# Demo workbook source review

Reviewed: 7 December 2026

## What the workbook proves — and does not prove

The sheet names and column patterns are consistent with several third-party B2B contact-finder exports. This is a forensic clue only: a matching schema does not establish which vendor or Actor generated a workbook. To prove provenance, obtain the original CSV/JSON export, Apify run ID/dataset ID, account billing record, or supplier invoice/contract.

The previously examined workbook has an `Early in Career` population and a separate phone-enriched population. Those rows contain professional profile fields such as job title, seniority, company and LinkedIn URL. Those attributes do not establish that someone is currently a final-year student, nor do they provide degree, college, university and passing year consistently. Treat such rows as professionals unless an authorised source supplies explicit education evidence.

## Apify actor matches found

### `code_crafter/leads-finder`

The Actor page describes the product as B2B contact-list generation using job-title, location, industry and company filters. Its stated outputs include work email, personal email, LinkedIn profile and mobile number (mobile on a paid plan). It describes its use as B2B prospecting. It is not presented as a current undergraduate-student registry.

Reference: https://apify.com/code_crafter/leads-finder

### `pipelinelabs/lead-scraper-apollo-zoominfo-lusha`

The Actor page calls the data a B2B contact database and its disclaimer states “Use for B2B prospecting only.” It advertises email, LinkedIn URL and phone numbers. It is not a fit for consumer/student MBA marketing under its published use restriction.

Reference: https://apify.com/pipelinelabs/lead-scraper-apollo-zoominfo-lusha

### Technical integration

The Apify Dataset Items API supports retrieving the records already stored in a dataset using `GET /v2/datasets/:datasetId/items`, with JSON output and offset/limit pagination. The new `apify_dataset` adapter implements read-only dataset retrieval. It does not run Actors or override their licensing restrictions.

Reference: https://docs.apify.com/api/v2/dataset-items-get

## Better-fit student lead source to qualify

IndiaStudyChannel publicly describes student leads as details voluntarily submitted by students seeking admission guidance for a specific course, including MBA. It says approved education agencies/institutions can access course-specific leads, and that APIs are available for integrations. Its published rules also say the data can only be used for admissions to the institute represented and must not be shared onward with another organisation.

Reference: https://www.indiastudychannel.com/pages/education-leads

**Qualification gate:** The MBA client must be the represented institute or obtain written confirmation from the provider that the proposed agency/client relationship, exact MBA product, lead use and transfer to the client are permitted. Do not integrate or export those records until this has been confirmed. Ask the provider for API documentation, field schema, lead freshness, course/degree intent, India/state coverage, price per accepted lead, duplicate/refund rules, consent wording, and a sample redacted export.

## LinkedIn option

LinkedIn Lead Sync can fetch responses already submitted through permitted lead forms. Access is a separate programme; Advertising API access alone is not enough. It requires the relevant permission (`r_marketing_leadgen_automation`) and an authorised ad account / owner role. It is not an API for searching arbitrary member profiles.

References:
- https://learn.microsoft.com/en-us/linkedin/marketing/lead-sync/leadsync
- https://learn.microsoft.com/en-us/linkedin/marketing/lead-sync/lead-sync-api-migration-guide

As checked in current Microsoft Learn documentation on 7 December 2026, Marketing API version `202610` is the latest listed release. Confirm supported versions before deploying because LinkedIn sunsets versions on a rolling schedule.

## Decision

1. Do not use the two identified B2B Apify actors as a student marketing source under their published terms.
2. Keep the read-only Apify Dataset connector for another provider/Actor only when its specific contract permits MBA marketing and client sharing.
3. Prioritise qualifying a true course-intent student-lead API such as IndiaStudyChannel, subject to its institute-only and no-onward-sharing restrictions.
4. Connect the client's LinkedIn Lead Sync account if it has existing form responses and approvals.
5. Keep all provider imports fail-closed until their source rights have been reviewed.
