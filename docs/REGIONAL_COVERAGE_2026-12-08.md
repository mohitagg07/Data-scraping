# Regional Academic Discovery — Karnataka, Tamil Nadu, Kerala and Andhra Pradesh

Updated: 2026-12-08

## Configured coverage

`config/source_seeds.csv` now contains 100 enabled source URLs:

| State | Seed URLs | What is included |
|---|---:|---|
| Karnataka | 31 | State university links directory, BCU/BU/BNU, state universities, technical, health and agricultural universities, and selected official affiliation/course pages |
| Tamil Nadu | 26 | Lok Bhavan state-university list, state universities, selected technical/agricultural universities and major deemed universities |
| Kerala | 21 | Higher Education Department and KSHEC portals, general and specialist universities, University of Kerala and Calicut affiliated-college directories |
| Andhra Pradesh | 22 | APSCHE and Technical Education portals, state universities, JNTU campuses, and selected agriculture/knowledge-technology universities |
| **Total** | **100** | Official academic discovery seed URLs, not a count of colleges or students |

The loader groups URLs by state and university, deduplicates identical URLs, and adds the base host to the allowlist so both `www.example.edu` and `example.edu` can be reached when the seed list identifies that institution domain.

## Official reference directories

- Karnataka: [Government of Karnataka Padakanaja university links](https://padakanaja.karnataka.gov.in/major_links).
- Tamil Nadu: [Lok Bhavan, Tamil Nadu — State Universities](https://lokbhavan.tn.gov.in/univerisites-in-tamil-nadu/).
- Kerala: [Higher Education Department — Universities](https://highereducation.kerala.gov.in/index.php/universities), [University of Kerala affiliated colleges](https://www.keralauniversity.ac.in/affiliated-colleges), and [University of Calicut affiliated colleges and programmes](https://www.cuonline.uoc.ac.in/college-list).
- Andhra Pradesh: [AP State Council of Higher Education](https://apsche.ap.gov.in/) and [Department of Technical Education](https://dteapengg.in/).
- National cross-check reference: [AISHE Higher Education Institution Directory](https://dashboard.aishe.gov.in/hedirectory/) and [UGC list of universities](https://www.ugc.gov.in/).

## Crawl behaviour and outputs

The crawler visits each university's configured official domain, observes `robots.txt`, limits response size and depth, and allocates its global page budget evenly across configured university sources.

Recommended Windows command:

```powershell
py -m prospect_engine.crawler_cli --seeds config/source_seeds.csv --output-dir output/academic_research --max-pages 40 --max-total-pages 1800 --max-depth 2
```

Outputs:

- `academic_sources.csv`: fetched source pages with degree-programme/year metadata, state, university, URL, status and provenance.
- `institution_directory.csv`: college/institution names and official website URLs linked from pages that are recognisable affiliated-college directories, plus the source directory URL.
- `run_report.json`: totals and status breakdowns by state and university, parser-error counts and institution links discovered.

The institution-directory extractor records institution names and website links only. It does not collect personal names, personal phone numbers, email addresses or student identifiers. It records external college websites as links but does not automatically crawl those external domains; a source should be reviewed and explicitly added to the seed registry first.

## What this does not claim

- 100 seed URLs do not mean 100 universities or complete statewide college coverage.
- A configured seed is not proof that a page is currently reachable; the run report records actual fetch results.
- A public affiliated-college directory is not a current final-year student register.
- Programme and academic-year metadata do not identify an individual student or verify that an individual is currently in the final year of a bachelor's degree.
- A name, valid-looking email or phone number is not proof of contact ownership, consent or permission to share the record with the client.

## How to obtain genuine student contacts

Use institutional partnerships, student-facing registration forms, approved campus campaigns, client-owned lead forms or licensed datasets that explicitly permit the client's stated use. Each record must retain source provenance, a purpose-specific permission basis, affirmative marketing consent, separate email and phone consent, consent timestamp/version/evidence and contact ownership verification. Import those records through the separate authorised contact pipeline. Never fill gaps using guessed emails, generic placement-office numbers, switchboards or phone numbers copied from unrelated professional profiles.
