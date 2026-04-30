"""Earnings transcript fetcher.

Sources (free):
  - SEC EDGAR full-text search (8-K filings include earnings PR + transcript pages)
  - Free transcript archives (Motley Fool, Seeking Alpha — public reads)

Paid sources (better quality):
  - earningscall.biz API (~$50/mo for full call audio + transcript)
  - Refinitiv (enterprise)

v0 wires SEC full-text via the search API; the operator can plug in
paid sources for cleaner extraction.
"""

from __future__ import annotations

from dataclasses import dataclass

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

USER_AGENT = "openclaw-products/substack-thesis (research)"


@dataclass
class Transcript:
    ticker: str
    fiscal_period: str       # e.g. "Q1 2026"
    call_date: str           # ISO YYYY-MM-DD
    text: str                # cleaned transcript or summary text
    source_url: str


@retry(stop=stop_after_attempt(2), wait=wait_exponential(min=1, max=4))
def fetch_8k_transcript(ticker: str, *, cik: str | None = None) -> Transcript | None:
    """Pull the latest 8-K item 2.02 (earnings) press release for `ticker`.

    Operator provides CIK if known; otherwise we search SEC by ticker.
    Returns the press-release-as-transcript text. (For full Q&A
    transcripts, plug in a paid API.)
    """
    cik = cik or _ticker_to_cik(ticker)
    if not cik:
        return None
    cik_padded = cik.zfill(10)
    url = f"https://data.sec.gov/submissions/CIK{cik_padded}.json"
    with httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=20.0) as c:
        r = c.get(url)
        if r.status_code != 200:
            return None
        data = r.json()

    recent = data.get("filings", {}).get("recent", {})
    forms = recent.get("form", [])
    accession_numbers = recent.get("accessionNumber", [])
    primary_documents = recent.get("primaryDocument", [])
    filing_dates = recent.get("filingDate", [])

    for i, form in enumerate(forms):
        if form == "8-K" and i < len(filing_dates):
            accession = accession_numbers[i].replace("-", "")
            doc = primary_documents[i]
            doc_url = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accession}/{doc}"
            try:
                with httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=20.0) as c:
                    r = c.get(doc_url)
                    if r.status_code != 200:
                        continue
                    text = r.text
            except httpx.HTTPError:
                continue
            return Transcript(
                ticker=ticker.upper(),
                fiscal_period="latest",
                call_date=filing_dates[i],
                text=text[:50_000],
                source_url=doc_url,
            )
    return None


def _ticker_to_cik(ticker: str) -> str | None:
    """SEC publishes a ticker→CIK mapping at company_tickers.json."""
    url = "https://www.sec.gov/files/company_tickers.json"
    try:
        with httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=15.0) as c:
            r = c.get(url)
            r.raise_for_status()
            data = r.json()
        for entry in data.values():
            if entry.get("ticker", "").upper() == ticker.upper():
                return str(entry["cik_str"])
    except httpx.HTTPError:
        pass
    return None
