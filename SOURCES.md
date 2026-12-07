# Starting sources (verified online on 29 Oct 2026)

1. **BCU affiliated colleges** — https://bcu.ac.in/index.php/academics/affiliated_colleges
   - BCU’s current site also announces migration to https://bcu.karnataka.gov.in/; the pipeline checks both official hostnames.
   - Official page contains affiliated college names and some institutional address/phone details. It is appropriate for institutional mapping; the parser output is heuristic and needs manual review.
2. **BCU convocation** — https://bcu.ac.in/index.php/home/convocation
   - Official page links to provisional rank lists. Public merit/rank lists are not a complete student roster.
3. **BCU affiliation notifications** — https://bcu.ac.in/index.php/academics/affiliation
   - Official affiliation notices may help establish current college relationships.
4. **Bangalore University official portal** — https://bangaloreuniversity.karnataka.gov.in/
5. **Bangalore University exam notification portal** — https://buofc.inhawk.com/Views/Notifications.aspx
   - Includes publicly published convocation rank-list notices and other examination notices. Some linked PDFs may be large, scanned, blocked, or table-formatted in a way that needs manual review.

## Interpretation

- The above sources can support college discovery and extract certain public academic rank/merit records.
- The sources do **not** provide a confirmed public API or complete public directory containing every student's personal mobile number/email.
- Never infer “final-year” or “passed-out” from filename/year alone. The extractor leaves `graduation_year` blank unless an explicit source field is later added.
- Source discovery is restricted to these official domains and linked legacy Bangalore University pages. If a legitimate official source is hosted elsewhere, add the exact verified hostname to the code's `ALLOWED_HOSTS` list only after checking its ownership and policies.


## Exact academic source PDFs used by current V5

The current V5 local extraction run uses four PDF files included under `output/pdfs/`:

- **BCU Commerce / M.Com admission merit list (BCU Karnataka Students)** — Official live URL recorded by the prior source run: https://bcu.ac.in/uploads/2026/08/mlist/M.Com_Merit_List_-_BCU_Students.pdf
- **BU Chemistry omnibus merit list** — https://bangaloreuniversity.karnataka.gov.in/uploads/media_to_upload1787824253.pdf
- **BU Mathematics final merit list** — https://bangaloreuniversity.karnataka.gov.in/uploads/media_to_upload1788180811.pdf
- **BU Physics final merit list** — https://bangaloreuniversity.karnataka.gov.in/uploads/media_to_upload1788158001.pdf
- **BU 2026–27 omnibus merit-list listing** — https://bangaloreuniversity.karnataka.gov.in/646/omnibus-merit-list-2026-27/en
- **BCU PG admissions listing** — https://bcu.ac.in/index.php/academics/pg_admission

The V5 script reparses the bundled PDF files locally; it does **not** perform a fresh HTTP request for each source. `source_inventory.csv` labels previous HTTP status observations separately from URLs with no status recorded. A URL listed in the inventory without an HTTP status must not be described as currently live-verified.

## V5 target-university scope rule

The Chemistry PDF has separate list sections:
- `Bangalore University (BU) Candidates` — counted in the current BU target pool.
- `Within Karnataka (WK) Candidates` — preserved separately in `non_target_karnataka_university_records.csv`, and not counted as BU/BCU.

The WK section is not enough to establish that a candidate's qualifying university is BU or BCU. Those records remain separate unless an additional source establishes individual affiliation.

## Current data limitations

The PDFs are postgraduate admission merit lists. Their prior-UG qualification fields do not form a complete roster of all currently enrolled undergraduate students. The listed documents do not provide the specific undergraduate affiliated college for each candidate in the extracted fields, so this is left blank. They also do not provide personal mobile/email fields; the V5 run has no contact enrichment.
