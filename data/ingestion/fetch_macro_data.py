"""data/ingestion/fetch_macro_data.py — Country macro: FRED, RBI DBIE, NSE indices."""
from __future__ import annotations
import time, datetime as dt
from typing import Optional, Dict
import requests
import pandas as pd
from pathlib import Path
import yaml
from utils.logger import get_logger

log = get_logger(__name__)

def _cfg():
    for p in ["config/secrets.yaml", "config/config.template.yaml"]:
        if Path(p).exists():
            with open(p) as f: return yaml.safe_load(f)
    return {}

FRED_BASE = "https://api.stlouisfed.org/fred/series/observations"

# FRED series IDs for common macro indicators
FRED_SERIES = {
    "india_cpi":       "INDCPIALLMINMEI",
    "india_rate":      "INDIRLTLT01STM",
    "usd_inr":         "DEXINUS",
    "fed_funds":       "FEDFUNDS",
    "us_10y":          "DGS10",
    "us_cpi":          "CPIAUCSL",
    "vix":             "VIXCLS",
    "dxy":             "DTWEXBGS",
    "brent_crude":     "DCOILBRENTEU",
    "gold":            "GOLDAMGBD228NLBM",
    "copper":          "PCOPPUSDM",
    "us_gdp_growth":   "A191RL1Q225SBEA",
    "india_gdp":       "INDGDPRQPSMEI",
    "global_pmi":      "CLVMNACSCAB1GQDE",   # proxy
}


class MacroDataFetcher:

    def __init__(self):
        cfg = _cfg()
        self.fred_key = (cfg.get("data_sources", {})
                            .get("fred", {}).get("api_key", ""))
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "EquityResearch/1.0"})

    def fetch_fred(self, series_id: str,
                   start: str = "2015-01-01") -> pd.DataFrame:
        if not self.fred_key or self.fred_key.startswith("${"):
            log.debug(f"FRED key not configured — skipping {series_id}")
            return pd.DataFrame()
        try:
            r = self.session.get(FRED_BASE, params={
                "series_id": series_id, "api_key": self.fred_key,
                "file_type": "json", "observation_start": start,
            }, timeout=15)
            r.raise_for_status()
            obs = r.json().get("observations", [])
            df = pd.DataFrame(obs)[["date", "value"]]
            df["value"] = pd.to_numeric(df["value"], errors="coerce")
            df["date"]  = pd.to_datetime(df["date"]).dt.date
            return df.dropna()
        except Exception as e:
            log.warning(f"FRED {series_id} failed: {e}")
            return pd.DataFrame()

    def fetch_all_india(self) -> Dict[str, pd.DataFrame]:
        india_ids = {k: v for k, v in FRED_SERIES.items()
                     if k.startswith("india_") or k in ("usd_inr",)}
        return {name: self.fetch_fred(sid) for name, sid in india_ids.items()}

    def fetch_all_global(self) -> Dict[str, pd.DataFrame]:
        global_ids = {k: v for k, v in FRED_SERIES.items()
                      if k not in ("india_cpi", "india_rate", "india_gdp")}
        return {name: self.fetch_fred(sid) for name, sid in global_ids.items()}

    def fetch_nse_index(self, index: str = "NIFTY 50",
                         period: str = "5y") -> pd.DataFrame:
        """Fetch NSE index via yfinance."""
        idx_map = {
            "NIFTY 50": "^NSEI", "NIFTY 500": "^NSEI",
            "SENSEX": "^BSESN", "NIFTY BANK": "^NSEBANK",
            "NIFTY IT": "^CNXIT", "NIFTY PHARMA": "^CNXPHARMA",
            "NIFTY AUTO": "^CNXAUTO",
        }
        yf_sym = idx_map.get(index, "^NSEI")
        try:
            import yfinance as yf
            df = yf.Ticker(yf_sym).history(period=period)
            if df.empty: return pd.DataFrame()
            df = df.reset_index()[["Date", "Close"]]
            df.columns = ["date", "close"]
            df["date"] = pd.to_datetime(df["date"]).dt.date
            return df
        except Exception as e:
            log.warning(f"NSE index fetch failed for {index}: {e}")
            return pd.DataFrame()

    def latest_value(self, series_id: str) -> Optional[float]:
        df = self.fetch_fred(series_id)
        if df.empty: return None
        return float(df["value"].iloc[-1])
