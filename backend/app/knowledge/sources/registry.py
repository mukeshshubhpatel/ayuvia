"""Medication data sources and what their licences let AYUVIA do with the data.

Each entry was checked against the source's own terms on the date in `terms_checked_on`.
`reuse` decides what the importer may keep and what the public pages may show:

- show:          store the facts and show them, with the attribution below.
- evidence:      store for reviewers only. Patients see our own reviewed wording plus a link.
- link:          store only a title and a link. Never copy the text.
- licence:       do not fetch until a licence or credentials are recorded in settings.

Re-check the terms at least once a year, and before any commercial launch.
"""
from dataclasses import dataclass
from datetime import date
from typing import Literal

Reuse = Literal["show", "evidence", "link", "licence"]


@dataclass(frozen=True)
class SourceInfo:
    key: str
    name: str
    publisher: str
    jurisdiction: Literal["IN", "US", "INTL"]
    homepage: str
    terms_url: str
    licence: str
    reuse: Reuse
    commercial_use: str
    attribution: str | None
    rate_limit: str
    terms_checked_on: date
    notes: str


CHECKED = date(2026, 12, 23)

SOURCES: dict[str, SourceInfo] = {s.key: s for s in [
    SourceInfo(
        key="abdm_drug_registry", name="ABDM Drug Registry", publisher="National Health Authority, Government of India",
        jurisdiction="IN", homepage="https://drugregistry.abdm.gov.in/",
        terms_url="https://www.pib.gov.in/PressReleasePage.aspx?PRID=2278991",
        licence="Government registry; access through ABDM sandbox and production onboarding",
        reuse="licence", commercial_use="Allowed for onboarded ABDM integrators, under ABDM terms",
        attribution="Source: ABDM Drug Registry, National Health Authority",
        rate_limit="Set by ABDM after onboarding", terms_checked_on=CHECKED,
        notes="Launched 29 June 2026: about 123,000 branded medicines, 10,000 generics and 29,000 substances, "
              "coded with SNOMED CT (built with CDSCO and NRCeS). The portal returned 403 to unregistered requests "
              "and no public API specification was found. Register at sandbox.abdm.gov.in, then set AC_ABDM_* settings, "
              "or import an export file with app.knowledge.india_import.",
    ),
    SourceInfo(
        key="cdsco", name="CDSCO approved drugs and safety notices", publisher="Central Drugs Standard Control Organisation",
        jurisdiction="IN", homepage="https://cdsco.gov.in/",
        terms_url="https://cdsco.gov.in/opencms/opencms/en/Copyright-Policy/",
        licence="Website contents may not be reproduced partly or fully without CDSCO's permission",
        reuse="link", commercial_use="Only with written permission from CDSCO",
        attribution="Source: Central Drugs Standard Control Organisation, Government of India",
        rate_limit="No API; do not scrape", terms_checked_on=CHECKED,
        notes="Use for verification by a reviewer: record the approval facts in our own words with a link to the CDSCO "
              "document. Bulk import of CDSCO lists needs written permission first.",
    ),
    SourceInfo(
        key="openfda", name="openFDA", publisher="U.S. Food and Drug Administration", jurisdiction="US",
        homepage="https://open.fda.gov/", terms_url="https://open.fda.gov/terms/",
        licence="Public domain (CC0 1.0) unless noted; do not imply FDA endorsement",
        reuse="show", commercial_use="Allowed",
        attribution="Data from openFDA (U.S. Food and Drug Administration). FDA does not endorse AYUVIA.",
        rate_limit="240 requests/minute; 1,000/day without a key, 120,000/day with AC_OPENFDA_API_KEY",
        terms_checked_on=CHECKED,
        notes="US approvals are not evidence of approval in India. Adverse-event (FAERS) counts are reports, not proof "
              "that the medicine caused the reaction, so they are kept for reviewers only.",
    ),
    SourceInfo(
        key="dailymed", name="DailyMed", publisher="U.S. National Library of Medicine", jurisdiction="US",
        homepage="https://dailymed.nlm.nih.gov/", terms_url="https://dailymed.nlm.nih.gov/dailymed/about-dailymed.cfm",
        licence="US product labels submitted by manufacturers; NLM does not review them before publication",
        reuse="evidence", commercial_use="Labels may be cited and linked; manufacturers' logos and images are not ours to reuse",
        attribution="Label information from DailyMed, U.S. National Library of Medicine",
        rate_limit="No published limit; keep requests slow", terms_checked_on=CHECKED,
        notes="US labelling only. Reviewers use it to check our wording; patients get a link.",
    ),
    SourceInfo(
        key="rxnorm", name="RxNorm (RxNav API)", publisher="U.S. National Library of Medicine", jurisdiction="US",
        homepage="https://lhncbc.nlm.nih.gov/RxNav/", terms_url="https://www.nlm.nih.gov/research/umls/rxnorm/docs/termsofservice.html",
        licence="Free API; RxNorm's own content (SAB=RXNORM) is open; some other vocabularies inside it are restricted",
        reuse="show", commercial_use="Allowed for RxNorm-sourced content; no NLM name or logo in the product",
        attribution="This product uses publicly available data courtesy of the U.S. National Library of Medicine (NLM), "
                    "National Institutes of Health, Department of Health and Human Services; NLM is not responsible for "
                    "the product and does not endorse or recommend this or any other product.",
        rate_limit="20 requests/second per IP address", terms_checked_on=CHECKED,
        notes="We keep only RxCUIs, names, strengths and dose forms. Classes from RxClass (ATC, SNOMED CT) carry "
              "their own licences and are not imported.",
    ),
    SourceInfo(
        key="medlineplus", name="MedlinePlus Connect", publisher="U.S. National Library of Medicine", jurisdiction="US",
        homepage="https://medlineplus.gov/medlineplus-connect/", terms_url="https://medlineplus.gov/copyright.html",
        licence="Drug pages are AHFS Consumer Medication Information, copyright ASHP; NLM welcomes linking",
        reuse="link", commercial_use="Linking only; copying the text needs ASHP's permission",
        attribution="Patient information from MedlinePlus (U.S. National Library of Medicine)",
        rate_limit="100 requests/minute; cache results 12-24 hours", terms_checked_on=CHECKED,
        notes="We store the page title and link, never the leaflet text.",
    ),
    SourceInfo(
        key="pubchem", name="PubChem", publisher="U.S. National Center for Biotechnology Information", jurisdiction="INTL",
        homepage="https://pubchem.ncbi.nlm.nih.gov/", terms_url="https://www.ncbi.nlm.nih.gov/home/about/policies/",
        licence="Freely available; individual depositors may restrict their own records",
        reuse="show", commercial_use="Allowed for computed identifiers and properties",
        attribution="Chemical data from PubChem (NCBI, U.S. National Library of Medicine)",
        rate_limit="5 requests/second, 400/minute", terms_checked_on=CHECKED,
        notes="We keep the compound ID, formula, molecular weight and InChIKey only.",
    ),
    SourceInfo(
        key="who_atc", name="WHO ATC/DDD Index", publisher="WHO Collaborating Centre for Drug Statistics Methodology",
        jurisdiction="INTL", homepage="https://atcddd.fhi.no/atc_ddd_index/", terms_url="https://atcddd.fhi.no/copyright_disclaimer/",
        licence="Copyright WHO Collaborating Centre; copying and distribution for commercial purposes is not allowed",
        reuse="licence", commercial_use="Needs a licence (order the index from the Centre)",
        attribution="ATC classification: WHO Collaborating Centre for Drug Statistics Methodology, Oslo",
        rate_limit="Searchable index only; no API", terms_checked_on=CHECKED,
        notes="Do not bulk-copy the index. Set AC_ATC_LICENSED=true once AYUVIA holds a licence.",
    ),
    SourceInfo(
        key="snomed_ct", name="SNOMED CT (India release)", publisher="NRCeS, Ministry of Health and Family Welfare",
        jurisdiction="IN", homepage="https://www.nrces.in/", terms_url="https://www.nrces.in/",
        licence="Free affiliate licence for use in India through NRCeS",
        reuse="licence", commercial_use="Allowed in India under the affiliate licence",
        attribution="SNOMED CT is a registered trademark of SNOMED International",
        rate_limit="Release files or the NRCeS terminology server", terms_checked_on=CHECKED,
        notes="Register with NRCeS before storing SNOMED CT codes from any source (RxClass included).",
    ),
]}


def info(key: str) -> SourceInfo:
    return SOURCES[key]
