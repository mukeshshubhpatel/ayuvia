"""Indian sources: the ABDM Drug Registry (after onboarding) and CDSCO (reviewer-entered, link only).

ABDM: the Drug Registry's open APIs are reached through ABDM onboarding (sandbox.abdm.gov.in). No public
API specification was available on 2026-12-23, so the search path comes from settings and the raw answer
is stored for a reviewer as `registry_entry` records; nothing becomes a brand automatically. Update
`_entries` once the onboarding documentation gives the response format.

CDSCO: the website may not be reproduced without permission, so there is no scraper. Reviewers record
approval facts in their own words, with a link to the CDSCO document, through app/knowledge/india_import.py.
"""
import hashlib
import json

from app.core.config import Settings
from app.knowledge.sources.http import SourceClient, SourceError
from app.knowledge.sources.names import Names
from app.knowledge.sources.us import Context, Found, Record


class NotConfigured(RuntimeError):
    pass


def abdm_ready(s: Settings) -> str | None:
    """None when the ABDM connector may run, else what is missing."""
    missing = [n for n in ("abdm_base_url", "abdm_drug_search_path", "abdm_client_id", "abdm_client_secret")
               if not getattr(s, n)]
    if missing:
        return ("ABDM Drug Registry needs onboarding (sandbox.abdm.gov.in). Missing settings: "
                + ", ".join("AC_" + m.upper() for m in missing))
    return None


def _session(client: SourceClient, s: Settings) -> str:
    body = client.post_json(s.abdm_base_url.rstrip("/") + s.abdm_session_path,
                            {"clientId": s.abdm_client_id, "clientSecret": s.abdm_client_secret})
    token = (body or {}).get("accessToken")
    if not token:
        raise SourceError("ABDM: session request returned no accessToken")
    return token


def _entries(body) -> list[dict]:
    if isinstance(body, list):
        return body
    for key in ("data", "results", "items", "drugs", "content"):
        if isinstance(body, dict) and isinstance(body.get(key), list):
            return body[key]
    return [body] if body else []


def abdm(client: SourceClient, names: Names, ctx: Context, settings: Settings, search_name: str) -> Found:
    reason = abdm_ready(settings)
    if reason:
        raise NotConfigured(reason)
    token = _session(client, settings)
    r = client.request("GET", settings.abdm_base_url.rstrip("/") + settings.abdm_drug_search_path,
                       params={"name": search_name}, headers={"Authorization": f"Bearer {token}"})
    out = Found("abdm_drug_registry")
    body = None if r is None else r.json()
    for e in _entries(body)[:25]:
        ident = next((str(e[k]) for k in ("id", "code", "drugId", "snomedCode", "conceptId") if isinstance(e, dict) and e.get(k)),
                     hashlib.sha256(json.dumps(e, sort_keys=True).encode()).hexdigest()[:16])
        title = next((str(e[k]) for k in ("name", "brandName", "genericName", "displayName", "term")
                      if isinstance(e, dict) and e.get(k)), search_name)
        out.records.append(Record(kind="registry_entry", external_id=f"abdm:{ident}", title=f"ABDM Drug Registry: {title}",
                                  url=None, jurisdiction="IN", data={"entry": e}))
    if not out.records:
        out.note = "No ABDM Drug Registry entries for this name"
    return out
