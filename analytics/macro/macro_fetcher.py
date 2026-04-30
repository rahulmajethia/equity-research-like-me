"""analytics/macro/macro_fetcher.py — FRED, RBI, World Bank macro series fetcher."""
from __future__ import annotations
import datetime as dt
from typing import Optional, Dict
import requests
import pandas as pd
from pathlib import Path
import yaml
from utils.logger import get_logger

log = get_logger(__name__)
FRED_BASE = "https://api.stlouisfed.org/fred/series/observations"

SERIES = {
    "usd_inr":    "DEXINUS",    "fed_funds":  "FEDFUNDS",
    "us_10y":     "DGS10",      "us_cpi":     "CPIAUCSL",
    "vix":        "VIXCLS",     "dxy":        "DTWEXBGS",
    "brent":      "DCOILBRENTEU","gold":      "GOLDAMGBD228NLBM",
    "copper":     "PCOPPUSDM",  "india_cpi":  "INDCPIALLMINMEI",
}

def _fred_key() -> str:
    for p in ["config/secrets.yaml","config/config.template.yaml"]:
        if Path(p).exists():
            cfg = yaml.safe_load(open(p))
            k = cfg.get("data_sources",{}).get("fred",{}).get("api_key","")
            if k and not k.startswith("${"): return k
    return ""

def fetch_fred_series(series_id: str, api_key: str,
                       start: str = "2010-01-01") -> pd.DataFrame:
    if not api_key:
        return pd.DataFrame()
    try:
        r = requests.get(FRED_BASE, params={"series_id": series_id, "api_key": api_key,
            "file_type": "json", "observation_start": start}, timeout=15)
        r.raise_for_status()
        obs = r.json().get("observations", [])
        df = pd.DataFrame(obs)[["date","value"]]
        df["value"] = pd.to_numeric(df["value"], errors="coerce")
        df["date"]  = pd.to_datetime(df["date"]).dt.date
        return df.dropna()
    except Exception as e:
        log.warning(f"FRED {series_id}: {e}"); return pd.DataFrame()

def fetch_snapshot() -> Dict[str, Optional[float]]:
    key = _fred_key()
    result = {}
    for name, sid in SERIES.items():
        df = fetch_fred_series(sid, key)
        result[name] = float(df["value"].iloc[-1]) if not df.empty else None
    return result

def fetch_india_macro() -> Dict[str, pd.DataFrame]:
    key = _fred_key()
    return {n: fetch_fred_series(s, key) for n,s in SERIES.items()
            if "india" in n or n in ("usd_inr",)}

def fetch_global_macro() -> Dict[str, pd.DataFrame]:
    key = _fred_key()
    return {n: fetch_fred_series(s, key) for n,s in SERIES.items()}
