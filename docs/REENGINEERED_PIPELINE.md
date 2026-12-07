# Re-engineered prospect data pipeline

## Purpose

Keep the active acquisition system data-only. It ingests already-submitted lead-form responses and permitted provider/institution exports; standardises, deduplicates and quality-checks the records; and writes reproducible local outputs. It does not send email/SMS, manage sales campaigns, scrape social profiles or scrape recruiter-only databases.

## Canonical architecture

- `prospect_engine/engine.py`: source registry, normalisation, explicit student/professional classification, exact deduplication, quarantine and reports.
- `prospect_engine/linkedin_lead_sync.py`: LinkedIn Lead Sync response retrieval and form answer/consent mapping.
- `prospect_engine/apify_dataset.py`: read-only retrieval of an existing Apify dataset. It does not start Actors.
- `prospect_engine/cli.py`: stable command-line entry point.
- `config/source_registry.example.json`: disabled-by-default source definitions.
- `output/prospect_engine/`: generated local outputs (gitignored).

The prior `lead_acquisition/` FastAPI registration/outreach portal and `v10_7_engine/` importer are legacy paths during migration and are not the canonical pipeline.

## Supported sources

1. CSV and JSONL exports where the provider's actual contract permits MBA marketing and sharing with the named client.
2. LinkedIn Lead Sync responses submitted by people through authorised client forms, subject to separate programme approval and access scope.
3. Apify Dataset Items from an already-created, authorised dataset, subject to exact Actor/provider terms and the downstream use licence.

The Apify Actor schema alone does not prove source provenance or permission. The two B2B actors identified from the demo's column pattern state B2B-only use, so they are not approved sources for consumer/student MBA promotion under their published terms.

## Fail-closed source gating

A source must explicitly set `enabled: true`, `is_authorized: true`, `allowed_purposes` containing `mba_marketing`, and `share_with_client: true`, plus a permission reference, evidence reference, reviewer and review date. Even then, the individual record must carry affirmative MBA-marketing consent and separate channel consents. The registry example defaults every source to disabled/unapproved.

## Refresh behaviour

Each run scans all enabled sources, normalises contacts, and compares exact normalized email/mobile keys against the persistent `master_records.csv`. New unique rows are appended, duplicates are logged separately, and cumulative outputs are rebuilt. A refresh does not create new source data; it retrieves newly submitted or newly exported source records. Without an authorised source token/export, the run correctly returns zero new leads.

## Classification and verification

Student classification requires explicit degree, college, university and graduation year. Entry-level job titles are not education records. Email syntax and Indian mobile formatting are not identity or ownership checks. Provider `deliverable`/`validated` labels remain separate metadata. The fully verified output requires explicit record-level owner-verification flags for both channels, plus consent for both.

## Deployment prerequisites

- A verified source contract / consent notice and transfer rights.
- API token or export from the approved source.
- Exact LinkedIn form question and consent IDs where Lead Sync is used.
- Local `.env` or deployment secrets; no credentials in Git.
- A private repository and a clean data-retention process before production datasets are stored.

See [Demo source review](DEMO_SOURCE_REVIEW.md) for current vendor/source findings.
