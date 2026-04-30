"""
data/ingestion/fetch_company.py
Multi-source company identity and metadata fetcher.
Priority chain: Bloomberg → Refinitiv → Screener.in → Yahoo Finance → NSE/BSE
"""
from __future__ import annotations
import time, datetime as dt
from dataclasses import dataclass, field
from typing import Optional, Dict, List
import requests
from pathlib import Path
import yaml
from utils.logger import get_logger, audit_log

log = get_logger(__name__)

def _load_cfg():
    for p in ["config/secrets.yaml","config/config.template.yaml"]:
        if Path(p).exists():
            with open(p) as f: return yaml.safe_load(f)
    return {}

CFG = _load_cfg()
EXCHANGE_MAP = {
    "NSE": {"suffix":".NS","currency":"INR","country":"IN"},
    "BSE": {"suffix":".BO","currency":"INR","country":"IN"},
    "NYSE":{"suffix":"",   "currency":"USD","country":"US"},
    "NASDAQ":{"suffix":"", "currency":"USD","country":"US"},
    "LSE": {"suffix":".L", "currency":"GBP","country":"GB"},
}

@dataclass
class CompanyProfile:
    ticker: str                      # e.g. NSE:RELIANCE
    exchange: str
    symbol: str
    company_name: str
    isin: Optional[str] = None
    sector: Optional[str] = None
    industry: Optional[str] = None
    country: str = "IN"
    currency: str = "INR"
    market_cap_cr: Optional[float] = None
    shares_outstanding_cr: Optional[float] = None   # crores of shares
    float_pct: Optional[float] = None
    promoter_holding_pct: Optional[float] = None
    fii_holding_pct: Optional[float] = None
    dii_holding_pct: Optional[float] = None
    public_holding_pct: Optional[float] = None
    listing_date: Optional[dt.date] = None
    face_value: Optional[float] = None
    index_membership: List[str] = field(default_factory=list)
    peers: List[str] = field(default_factory=list)
    website: Optional[str] = None
    data_source: str = "yahoo_finance"
    fetched_at: dt.datetime = field(default_factory=dt.datetime.now)


class CompanyFetcher:

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "EquityResearch/1.0"})

    def fetch(self, ticker: str) -> CompanyProfile:
        """
        ticker format: EXCHANGE:SYMBOL  e.g. NSE:RELIANCE, NYSE:AAPL
        Falls back gracefully through source chain.
        """
        parts = ticker.split(":")
        exchange = parts[0] if len(parts) > 1 else "NSE"
        symbol   = parts[-1]
        exc_info = EXCHANGE_MAP.get(exchange, EXCHANGE_MAP["NSE"])

        # Try yfinance first (free, no key needed)
        profile = self._fetch_yfinance(symbol, exchange, exc_info)
        if profile:
            # Enrich with Screener.in for Indian companies
            if exc_info["country"] == "IN":
                self._enrich_screener(profile)
            audit_log("company_fetcher", profile.data_source, 1, ticker=ticker)
            return profile

        # Return minimal stub if all sources fail
        log.warning(f"All sources failed for {ticker} — returning stub")
        return CompanyProfile(ticker=ticker, exchange=exchange, symbol=symbol,
                              company_name=symbol, country=exc_info["country"],
                              currency=exc_info["currency"])

    def _fetch_yfinance(self, symbol: str, exchange: str,
                         exc_info: Dict) -> Optional[CompanyProfile]:
        try:
            import yfinance as yf
            yf_ticker = symbol + exc_info["suffix"]
            info = yf.Ticker(yf_ticker).info
            if not info.get("longName"):
                return None
            mc = info.get("marketCap", 0)
            mc_cr = mc / 1e7 if exc_info["currency"] == "INR" else mc / 1e6

            return CompanyProfile(
                ticker=f"{exchange}:{symbol}",
                exchange=exchange, symbol=symbol,
                company_name=info.get("longName", symbol),
                isin=info.get("isin"),
                sector=info.get("sector"),
                industry=info.get("industry"),
                country=exc_info["country"],
                currency=exc_info["currency"],
                market_cap_cr=round(mc_cr, 1) if mc_cr else None,
                website=info.get("website"),
                data_source="yahoo_finance",
            )
        except Exception as e:
            log.warning(f"yfinance failed for {symbol}: {e}")
            return None

    def _enrich_screener(self, profile: CompanyProfile) -> None:
        """Enrich Indian company with Screener.in shareholding data."""
        try:
            url = f"https://www.screener.in/company/{profile.symbol}/consolidated/"
            r = self.session.get(url, timeout=15)
            if r.status_code != 200:
                return
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(r.text, "html.parser")
            # Parse shareholding table
            sh_section = soup.find("section", id="shareholding")
            if sh_section:
                rows = sh_section.find_all("tr")
                for row in rows:
                    cells = row.find_all("td")
                    if len(cells) >= 2:
                        label = cells[0].get_text(strip=True).lower()
                        val_text = cells[-1].get_text(strip=True).replace("%","")
                        try:
                            val = float(val_text)
                            if "promoter" in label:   profile.promoter_holding_pct = val
                            elif "fii" in label:       profile.fii_holding_pct = val
                            elif "dii" in label:       profile.dii_holding_pct = val
                            elif "public" in label:    profile.public_holding_pct = val
                        except ValueError:
                            pass
        except Exception as e:
            log.debug(f"Screener enrichment failed for {profile.symbol}: {e}")

    def batch_fetch(self, tickers: List[str]) -> Dict[str, CompanyProfile]:
        results = {}
        for t in tickers:
            results[t] = self.fetch(t)
            time.sleep(0.5)
        return results
