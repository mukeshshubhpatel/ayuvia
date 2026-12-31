# Medication data sources

AYUVIA collects medicine facts from free public sources so reviewers can check and extend our own medicine pages. Free to access does not always mean free to reuse commercially, so each source was checked against its own terms, and the code enforces what each licence allows.

Terms were checked on **23 December 2026**. Check them again at least once a year and before any commercial launch. The rules live in code in [`backend/app/knowledge/sources/registry.py`](../backend/app/knowledge/sources/registry.py) (licences) and [`policy.py`](../backend/app/knowledge/sources/policy.py) (what the public may see).

## How the data flows

```
ABDM Drug Registry*  CDSCO (reviewer-entered)      DailyMed  openFDA  MedlinePlus  RxNorm  PubChem
        \                   |                            \       |        |         /       /
         `---------> drug_source_records / drug_codes  <------------------------------------'
                      (status: new / suggested, source, licence, fetched_at, content hash, run log)
                                         |
                           reviewer accepts / dismisses (audit-logged)
                                         |
                       medicine page: only accepted items the licence allows
```
\* ABDM needs onboarding first; see below.

- Every record stores its source, URL, when it was fetched, and a hash of its content. Each fetch is logged in `source_sync_runs`, which gives the update history.
- When a later fetch finds different content, the record goes back to `new` for another review.
- Nothing is published automatically. Our own reviewed text (uses, side effects, precautions) stays the main content. Source records are evidence for reviewers plus, where allowed, links and identifiers.

## Sources and what each licence allows

| Source | Data we take | Licence and terms | What AYUVIA does |
| --- | --- | --- | --- |
| **ABDM Drug Registry** (NHA) | Brand and generic names, compositions, forms, SNOMED CT codes | Government registry. Launched 29 June 2026 with about 123,000 branded medicines, 10,000 generics and 29,000 substances ([PIB](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2278991)). APIs are open to onboarded ABDM integrators. | **Blocked until onboarded.** Register at [sandbox.abdm.gov.in](https://sandbox.abdm.gov.in/), then set `AC_ABDM_*`. Exports can be loaded with `india_import abdm`. Brands arrive `unverified`. |
| **CDSCO** approvals and notices | Approval facts, banned and withdrawn products | [Copyright policy](https://cdsco.gov.in/opencms/opencms/en/Copyright-Policy/): contents may not be reproduced without permission. | **Link only, no scraper.** Reviewers record approval facts in their own words with a link (`india_import approvals`). Bulk import needs written permission from CDSCO. |
| **DailyMed** (NLM) | US label list, set IDs | US labels submitted by manufacturers; NLM does not review them. | Reviewer evidence. Patients get a link only. |
| **openFDA** (FDA) | Label sections, UNII, FDA applications, recalls, adverse-event counts | [Terms](https://open.fda.gov/terms/): CC0 public domain; no implied FDA endorsement. 240 requests/min; 1,000/day without a key, 120,000/day with `AC_OPENFDA_API_KEY`. | Label text: reviewers only. US approvals are shown labelled "United States", with the line "A US approval does not mean the medicine is approved in India". **Recalls and adverse-event reports are never public.** |
| **MedlinePlus Connect** (NLM) | Patient leaflet title and link | Drug pages are AHFS text, copyright ASHP ([copyright](https://medlineplus.gov/copyright.html)). 100 requests/min. | **Link only.** The leaflet text is never stored. |
| **RxNorm / RxNav** (NLM) | RxCUI, names, clinical drugs (strength and form) | [Terms](https://www.nlm.nih.gov/research/umls/rxnorm/docs/termsofservice.html): RxNorm's own content is free to use; attribution required; no NLM name or logo in the product. 20 requests/s. RxClass ATC and SNOMED CT classes carry separate licences. RxNav's interaction API was discontinued on 2 January 2024. | RxCUI shown once verified, with the NLM attribution statement. RxClass is not used. |
| **PubChem** (NCBI) | CID, formula, molecular weight, InChIKey | Free; some depositors restrict their own records. 5 requests/s. | Identifiers only. |
| **WHO ATC/DDD** | ATC codes | [Copyright](https://atcddd.fhi.no/copyright_disclaimer/): copying and distribution for commercial purposes is not allowed. | **Not fetched.** The ATC codes already stored on our 35 medicines are **hidden from public pages** until `AC_ATC_LICENSED=true`. |
| **SNOMED CT** (NRCeS) | Concept codes | Free affiliate licence in India through [NRCeS](https://www.nrces.in/). | SNOMED codes are dropped on import until `AC_SNOMED_LICENSED=true`. |

## Safety rules the code enforces

1. **US is not India.** A US approval or label is never presented as approval in India. India items (CDSCO, ABDM) are listed first; US items are labelled.
2. **Adverse-event reports are not side effects.** FAERS counts are stored with a caveat for reviewers and are never returned by the public API. They are reports, not proof that the medicine caused the reaction.
3. **No copied licensed text.** MedlinePlus and CDSCO text is never stored. Label text is never shown to patients.
4. **A reviewer decides.** Records arrive as `new` and codes as `suggested`. Accepting a record requires a note on what was checked. Every decision is in the audit log. A qualified pharmacist or medical reviewer must do this work before launch; the demo reviewer is a placeholder.
5. **No dosing from sources or AI.** Doses are never shown, and nothing from a source or from AI is presented as a prescribing instruction.

## Running it

```bat
cd backend
.venv\Scripts\alembic upgrade head
:: all medicines, all free sources (takes about 3 minutes; safe to repeat)
.venv\Scripts\python -m app.knowledge.enrich --all
:: one medicine, chosen sources
.venv\Scripts\python -m app.knowledge.enrich --drug metformin --sources rxnorm,openfda
:: India data entered by people
.venv\Scripts\python -m app.knowledge.india_import approvals approvals.csv --dry-run
.venv\Scripts\python -m app.knowledge.india_import abdm abdm_export.csv
```

Run order follows the integration plan (ABDM, CDSCO, DailyMed, openFDA, MedlinePlus, RxNorm). RxNorm runs before MedlinePlus because MedlinePlus is looked up by RxCUI. CSV column formats are in the docstring of [`india_import.py`](../backend/app/knowledge/india_import.py).

Reviewers work in **Admin → Medical knowledge → Source evidence**, which has three parts:
- **Records**: accept or dismiss each record. India records take patient wording in English and Hindi. A "Fetch sources again" button is included.
- **Codes**: verify or reject suggested codes.
- **Sources & licences**: the table above, with record counts and last fetch times.

### First run (23 December 2026)

- **Collected**: 300 records and 141 suggested codes for the 35 medicines, with no errors.
- **Domperidone**: not approved in the US, so it has no FDA or DailyMed data. RxNorm and PubChem still matched.
- **ORS**: a WHO formula mixture, so no single-compound source applies.
- **Not fetched**: ABDM (not yet onboarded), CDSCO (permission needed) and WHO ATC (licence needed).

## Before launch

- Get ABDM sandbox credentials and the Drug Registry API documentation, then map its response in `app/knowledge/sources/india.py` (`_entries`).
- Ask CDSCO for written permission to reuse approval lists, or keep entering facts by hand with links.
- Buy a WHO ATC/DDD licence, or keep ATC codes hidden from patients.
- Register with NRCeS for SNOMED CT.
- Get a free openFDA API key.
- Have a pharmacist review every accepted record.
