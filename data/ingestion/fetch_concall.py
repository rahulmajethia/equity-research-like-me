"""data/ingestion/fetch_concall.py — Earnings call transcript fetcher."""
from __future__ import annotations
import re, time
from typing import Optional, List
import requests
from utils.logger import get_logger

log = get_logger(__name__)


class ConCallFetcher:

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "EquityResearch/1.0"})

    def fetch_transcript(self, symbol: str,
                          quarter: Optional[str] = None) -> Optional[str]:
        """
        Fetch earnings call transcript.
        Sources: Screener.in conference calls → Motilal/Kotak PDF links.
        Returns plain text of transcript or None.
        """
        try:
            url = f"https://www.screener.in/company/{symbol}/concalls/"
            r = self.session.get(url, timeout=20)
            if r.status_code != 200:
                return None
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(r.text, "html.parser")
            links = soup.find_all("a", href=re.compile(r"\.pdf$", re.I))
            if not links:
                return None
            # Get most recent (or matching quarter)
            target = links[0]
            if quarter:
                for link in links:
                    if quarter.lower() in link.get_text(strip=True).lower():
                        target = link
                        break
            pdf_url = target["href"]
            if not pdf_url.startswith("http"):
                pdf_url = "https://www.screener.in" + pdf_url
            log.info(f"ConCall PDF: {pdf_url}")
            return pdf_url   # Return URL; caller uses PDF parser
        except Exception as e:
            log.warning(f"ConCall fetch failed for {symbol}: {e}")
            return None

    def list_available(self, symbol: str) -> List[dict]:
        """List all available concall documents for a company."""
        try:
            url = f"https://www.screener.in/company/{symbol}/concalls/"
            r = self.session.get(url, timeout=15)
            if r.status_code != 200:
                return []
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(r.text, "html.parser")
            results = []
            for row in soup.find_all("li", class_="concall"):
                a = row.find("a")
                if a:
                    results.append({"title": a.get_text(strip=True), "url": a["href"]})
            return results
        except Exception as e:
            log.warning(f"ConCall list failed for {symbol}: {e}")
            return []
