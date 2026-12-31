"""A careful HTTP client for public data APIs: slow, identifies itself, retries politely."""
import logging
import time
from urllib.parse import urlsplit

import httpx

log = logging.getLogger("ayuvia.sources")

USER_AGENT = "AYUVIA-medication-importer/1.0"

# Minimum seconds between two requests to the same host, kept well under each published limit.
MIN_INTERVAL = {
    "api.fda.gov": 0.30,                  # 240/min
    "rxnav.nlm.nih.gov": 0.10,            # 20/s
    "dailymed.nlm.nih.gov": 0.50,
    "connect.medlineplus.gov": 0.70,      # 100/min
    "pubchem.ncbi.nlm.nih.gov": 0.25,     # 5/s
}
DEFAULT_INTERVAL = 0.5


class SourceError(RuntimeError):
    """The source could not be reached or answered with an error we cannot recover from."""


class SourceClient:
    def __init__(self, transport: httpx.BaseTransport | None = None, timeout: float = 20.0, retries: int = 3,
                 sleep=time.sleep, openfda_api_key: str | None = None) -> None:
        self._openfda_key = openfda_api_key
        self._http = httpx.Client(transport=transport, timeout=timeout, follow_redirects=True,
                                  headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
        self._last: dict[str, float] = {}
        self._retries = retries
        self._sleep = sleep

    def close(self) -> None:
        self._http.close()

    def __enter__(self) -> "SourceClient":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def _wait(self, host: str) -> None:
        gap = MIN_INTERVAL.get(host, DEFAULT_INTERVAL)
        elapsed = time.monotonic() - self._last.get(host, 0.0)
        if elapsed < gap:
            self._sleep(gap - elapsed)
        self._last[host] = time.monotonic()

    def request(self, method: str, url: str, **kw) -> httpx.Response | None:
        """Return the response, or None for 404 (most of these APIs answer 404 for "no matches")."""
        host = urlsplit(url).hostname or ""
        if host == "api.fda.gov" and self._openfda_key:
            kw["params"] = {**(kw.get("params") or {}), "api_key": self._openfda_key}
        for attempt in range(self._retries + 1):
            self._wait(host)
            try:
                r = self._http.request(method, url, **kw)
            except httpx.HTTPError as e:
                if attempt == self._retries:
                    raise SourceError(f"{host}: {e.__class__.__name__}") from e
                self._sleep(2 ** attempt)
                continue
            if r.status_code == 404:
                return None
            if r.status_code == 429 or r.status_code >= 500:
                if attempt == self._retries:
                    raise SourceError(f"{host}: HTTP {r.status_code}")
                retry_after = r.headers.get("Retry-After", "")
                self._sleep(float(retry_after) if retry_after.isdigit() else 2 ** (attempt + 1))
                continue
            if r.status_code >= 400:
                raise SourceError(f"{host}: HTTP {r.status_code}")
            return r
        raise SourceError(f"{host}: no response")  # pragma: no cover

    def get_json(self, url: str, params: dict | None = None) -> dict | None:
        r = self.request("GET", url, params=params)
        if r is None:
            return None
        try:
            return r.json()
        except ValueError as e:
            raise SourceError(f"{urlsplit(url).hostname}: response was not JSON") from e

    def post_json(self, url: str, body: dict, headers: dict | None = None) -> dict | None:
        r = self.request("POST", url, json=body, headers=headers)
        return None if r is None else r.json()
