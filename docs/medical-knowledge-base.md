# Medical knowledge base

The knowledge base powers three features: the **symptom checker**, the **disease and condition library**, and **medicine information** (including the interaction checker). This document covers where the content comes from, how to add more, how review works, and how the symptom checker reaches its answers.

## What is in it today

| Content | Count | Status |
| --- | --- | --- |
| Symptoms (English, Hindi and Hinglish synonyms, follow-up questions) | 96 | Loaded with the seed |
| Conditions (all standard fields in English; name, description, emergency signs and "when to see a doctor" in Hindi) | 40 | Published under a **placeholder** reviewer |
| Medicines (generic) | 35 | Published under a **placeholder** reviewer |
| Indian brands | 43 | **Unverified**: shown with an "unverified" label |
| Drug–drug interactions | 30 | Published under a **placeholder** reviewer |

This is a starter set chosen for India's disease burden: vector-borne fevers, TB, diarrhoeal disease, diabetes, hypertension, anaemia and others. It is not "thousands of conditions". Writing that much content properly needs licensed sources and clinical reviewers (see below). The importer and the review workflow are built so the set can grow safely.

Every condition record carries the fields the blueprint asks for:

| Blueprint field | Where it lives |
| --- | --- |
| Disease ID | `conditions.id` (UUID), `slug`, plus `icd10_code`, `icd11_code`, `snomed_ct_id` |
| Name, alternative names, description | `condition_texts` per language: `name`, `fields.alternative_names`, `fields.description` |
| Symptoms, causes, risk factors, diagnosis, treatment, prevention | `condition_texts.fields.*` (lists of plain-language points) |
| When to seek emergency care | `fields.emergency_signs` (plus `when_to_see_doctor`) |
| India-specific information | `fields.india_notes`, `india_priority`, `seasonal_months` |
| References | `condition_references` (title, publisher, URL) |
| Medical reviewer, last reviewed date | `reviewer_id`, `reviewed_at`, `next_review_due` (12 months later) |

## Sources and licensing

**Rule:** do not copy text from WebMD, Mayo Clinic, 1mg, Practo, MIMS, CIMS or any other commercial site, and do not scrape them. Write content in our own words from the sources below, cite them, and have a clinician review it.

| Need | Source | Licence notes |
| --- | --- | --- |
| Clinical terms | **SNOMED CT** through the National Release Centre for SNOMED CT (NRCeS, MoHFW) | Free for use within India after registering with NRCeS. Store concept IDs in `snomed_ct_id`. |
| Disease codes | **ICD-10** (current Indian reporting) and **ICD-11** (WHO API) | ICD-11 API needs free registration with WHO. ICD-11 content is CC BY-ND 3.0 IGO: codes and titles may be used, not modified. |
| Lab tests | **LOINC** | Free under the Regenstrief LOINC licence (accept the terms before use). |
| Disease content | WHO fact sheets, ICMR guidelines, MoHFW / NCVBDC / NTEP programme guidelines, NCBI Bookshelf (StatPearls), MedlinePlus health topics | Cite and paraphrase. Do not copy whole passages. MedlinePlus *drug* monographs (AHFS) are licensed content: link to them, never copy them. |
| India data | NFHS-5, HMIS, IDSP | Public reports. Use for `india_notes` and prevalence. |
| Approved drugs | **CDSCO** approval lists | Public; no bulk API. Use to verify brands and approvals. |
| Essential medicines | **NLEM 2022** | Public. Sets `nlem_listed`. |
| Generic availability | Jan Aushadhi (PMBJP) product list | Public. |
| Drug labels | DailyMed (US labels) and Indian package inserts | Use as references. Automated collection from free sources and its licence rules: [medication-data-sources.md](medication-data-sources.md). |
| Interactions | A validated, licensed interaction database | **DrugBank is free only for non-commercial use**; a commercial product needs a paid licence. The 30 seed interactions are well-established pairs written from label information. They are not a complete database. |
| Indian brand names | CDSCO approvals, pack labels, licensed brand databases | Do not scrape pharmacy sites. Every brand stays "unverified" until a reviewer records evidence. |
| Interoperability | ABDM / NRCeS FHIR profiles | For the later health-records work. |

## Adding content (bulk import)

Prepare a JSON file and run the importer from `backend/`:

```powershell
.venv\Scripts\python -m app.knowledge.importer conditions my_conditions.json --source "ICMR guideline 2024, written by Dr X" --dry-run
.venv\Scripts\python -m app.knowledge.importer conditions my_conditions.json --source "ICMR guideline 2024, written by Dr X"
```

Kinds: `symptoms`, `conditions`, `medicines`, `brands`, `interactions`. See [backend/app/knowledge/examples/conditions_example.json](../backend/app/knowledge/examples/conditions_example.json) for the condition format; [backend/app/knowledge/schemas.py](../backend/app/knowledge/schemas.py) defines every format.

- The whole file is validated first. Any error stops the import and saves nothing.
- Imported records are always **drafts**. Patients do not see them until a reviewer publishes them.
- An import never overwrites a published record unless you pass `--replace-published`, which moves the record back to draft for review again.
- Brands are always imported as **unverified**.
- Every import is written to the tamper-evident audit log.

## Review workflow

In the website, sign in as a content reviewer or platform admin and open **Admin → Medical knowledge**.

1. **Drafts to review** lists drafts with anything that blocks publishing: empty required sections, no references, no symptoms linked to the condition.
2. **Approve & publish** records the reviewer and date and sets the next review for 12 months later. The API refuses to publish a record that still has problems.
3. **Review due** lists published records whose 12-month review is near. Renew them after re-checking, or unpublish them.
4. **Brand verification** needs written evidence (for example, the CDSCO approval or pack label checked). The evidence goes into the audit log.

Before launch, replace the placeholder reviewer: a named, qualified clinician must re-review every seeded record in English and Hindi.

## How the symptom checker decides

The symptom checker does **not** use AI to make medical decisions. Every result comes from rules and the reviewed knowledge base, so it is repeatable and can be audited (`engine_version` is returned with each result).

1. **Reading the description.** Free text in English, Hindi (Devanagari) or Hinglish is matched against each symptom's synonyms. It understands negation ("no vomiting", "ulti nahi") and durations ("3 din se", "for two weeks"). The person can also pick symptoms from a list.
2. **Warning signs first.** 23 emergency rules run before anything else: possible heart attack or stroke, severe breathing difficulty, dengue warning signs, snake bite, suicidal thoughts (Tele-MANAS 14416), pregnancy danger signs, fever in a baby under 3 months, and others. If a rule fires, the result is "get emergency care now" with call buttons for 108 and 112.
3. **Ranking possible conditions.** Each condition lists its symptoms with weights. Ranking combines how many key symptoms match, how common the condition is, and the season (for example, monsoon for dengue and malaria). Age and sex limits are applied. Results are labelled strong, possible or weak match; no percentage is shown.
4. **Follow-up questions.** Up to 3 questions at a time: first about the warning signs of the likely conditions, then the symptoms that best tell them apart. Answering re-runs the check.
5. **How urgently to get care.** The result is one of five levels: emergency, urgent (within 24 hours), soon (2–3 days), routine, or self-care. It is raised for fever lasting 3 days or more, cough lasting 2 weeks or more (with a TB testing note), severe symptoms, infants, people aged 65 or over, and pregnancy.

### Optional AI reading step

When it is switched on, AI can read the free-text description instead of word matching. AI only turns text into symptom codes from our own list. It never ranks conditions or gives advice.

- Off by default. To turn it on, set `AC_SYMPTOM_AI_ENABLED=true` and `AC_ANTHROPIC_API_KEY=...` in `backend/.env`.
- Even when it is on, each person must tick a consent box first. Only the typed text is sent: not the person's age, sex, account or other answers.
- If the AI call fails, times out or declines, the checker silently falls back to word matching.
- **Before using it with real patients:** the text leaves India and goes to a US AI provider. Get legal review under the DPDP Act 2023 (notice, consent and cross-border transfer), sign a data processing agreement with zero-retention terms, and record it in the privacy notice.

## Limits

- The checker covers 40 conditions. It will miss conditions outside the library and says so when nothing matches.
- It has not been clinically validated. Before launch it needs a test set of clinical vignettes reviewed by physicians, with emergency-detection sensitivity measured, and the results should be published.
- Hindi content needs professional medical translation review; other Indian languages are not yet supported.
- The interaction list is a starter set, not a complete database (see licensing above).
- Rate limiting for the public endpoints is still to be added (planned with Redis).
