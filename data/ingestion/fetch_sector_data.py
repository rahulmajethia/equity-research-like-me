"""data/ingestion/fetch_sector_data.py — Sector aggregates, peer lists, industry KPIs."""
from __future__ import annotations
import json, time
from pathlib import Path
from typing import Dict, List, Optional
import requests
import pandas as pd
from utils.logger import get_logger

log = get_logger(__name__)


class SectorDataFetcher:

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "EquityResearch/1.0"})
        self._kpis = self._load_sector_kpis()

    def _load_sector_kpis(self) -> Dict:
        path = Path("config/sector_kpis.json")
        if path.exists():
            with open(path) as f:
                return json.load(f)
        return {}

    def get_sector_kpis(self, sector: str) -> Dict:
        return self._kpis.get(sector.upper(), {})

    def fetch_sector_peers(self, symbol: str,
                            exchange: str = "NSE",
                            top_n: int = 10) -> List[str]:
        """Return list of peer ticker symbols from Screener.in."""
        try:
            url = f"https://www.screener.in/company/{symbol}/"
            r = self.session.get(url, timeout=15)
            if r.status_code != 200:
                return []
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(r.text, "html.parser")
            peers = []
            for a in soup.select("a.button-plain"):
                href = a.get("href", "")
                if "/company/" in href:
                    peer_sym = href.split("/company/")[-1].strip("/")
                    if peer_sym and peer_sym != symbol:
                        peers.append(f"{exchange}:{peer_sym}")
            return peers[:top_n]
        except Exception as e:
            log.warning(f"Peer fetch failed for {symbol}: {e}")
            return []

    def fetch_sector_valuation(self, sector: str,
                                exchange: str = "NSE") -> pd.DataFrame:
        """
        Fetch aggregate sector valuation data.
        Uses NSE/BSE sector indices. Returns DataFrame with P/E, P/B, dividend yield.
        """
        SECTOR_INDICES = {
            "IT":      "^CNXIT",
            "PHARMA":  "^CNXPHARMA",
            "BANKING": "^NSEBANK",
            "FMCG":    "^CNXFMCG",
            "AUTO":    "^CNXAUTO",
            "ENERGY":  "^CNXENERGY",
            "METALS":  "^CNXMETAL",
            "INFRA":   "^CNXINFRA",
        }
        yf_sym = SECTOR_INDICES.get(sector.upper())
        if not yf_sym:
            return pd.DataFrame()
        try:
            import yfinance as yf
            info = yf.Ticker(yf_sym).info
            return pd.DataFrame([{
                "sector": sector,
                "pe_ratio": info.get("trailingPE"),
                "pb_ratio": info.get("priceToBook"),
                "dividend_yield": info.get("dividendYield"),
                "market_cap_cr": info.get("marketCap", 0) / 1e7,
            }])
        except Exception as e:
            log.warning(f"Sector valuation failed for {sector}: {e}")
            return pd.DataFrame()
