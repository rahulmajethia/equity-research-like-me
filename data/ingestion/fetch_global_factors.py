"""
data/ingestion/fetch_global_factors.py
Fetch cross-asset global factors: DXY, oil, gold, US rates, VIX,
FII/DII flows (NSE), global PMI, commodity prices.
These feed directly into macro_linkage_analyzer and commodity_linkage.
"""
from __future__ import annotations
import datetime as dt
from typing import Dict, Optional
import pandas as pd
from data.ingestion.fetch_macro_data import MacroDataFetcher
from utils.logger import get_logger, timed

log = get_logger(__name__)

COMMODITY_SYMBOLS = {
    "brent_crude":   "BZ=F",
    "wti_crude":     "CL=F",
    "natural_gas":   "NG=F",
    "gold":          "GC=F",
    "silver":        "SI=F",
    "copper":        "HG=F",
    "aluminium":     "ALI=F",
    "steel_hrc":     "HRC=F",
    "coal":          "MTF=F",
    "palm_oil":      "FCPO.KL",
    "rubber":        "RSS3=F",
    "cotton":        "CT=F",
}

CURRENCY_PAIRS = {
    "usd_inr": "INR=X",
    "eur_inr": "EURINR=X",
    "gbp_inr": "GBPINR=X",
    "jpy_inr": "JPYINR=X",
    "cny_inr": "CNYINR=X",
    "dxy":     "DX-Y.NYB",
}


class GlobalFactorsFetcher:

    def __init__(self):
        self.macro = MacroDataFetcher()

    @timed
    def fetch_commodity(self, name: str, period: str = "2y") -> pd.DataFrame:
        symbol = COMMODITY_SYMBOLS.get(name)
        if not symbol:
            log.warning(f"Unknown commodity: {name}")
            return pd.DataFrame()
        try:
            import yfinance as yf
            df = yf.Ticker(symbol).history(period=period)
            if df.empty: return pd.DataFrame()
            df = df.reset_index()[["Date","Close"]]
            df.columns = ["date","price"]
            df["date"] = pd.to_datetime(df["date"]).dt.date
            df["commodity"] = name
            return df
        except Exception as e:
            log.warning(f"Commodity fetch failed for {name}: {e}")
            return pd.DataFrame()

    @timed
    def fetch_fx(self, pair: str = "usd_inr", period: str = "2y") -> pd.DataFrame:
        symbol = CURRENCY_PAIRS.get(pair)
        if not symbol: return pd.DataFrame()
        try:
            import yfinance as yf
            df = yf.Ticker(symbol).history(period=period)
            if df.empty: return pd.DataFrame()
            df = df.reset_index()[["Date","Close"]]
            df.columns = ["date","rate"]
            df["date"] = pd.to_datetime(df["date"]).dt.date
            df["pair"] = pair
            return df
        except Exception as e:
            log.warning(f"FX fetch failed for {pair}: {e}")
            return pd.DataFrame()

    @timed
    def fetch_fii_dii_flows(self) -> pd.DataFrame:
        """
        Fetch FII/DII equity flows from NSE.
        Returns DataFrame(date, fii_net_cr, dii_net_cr).
        """
        try:
            import requests
            url = "https://www.nseindia.com/api/fiidiiTradeReact"
            r = requests.get(url, headers={"User-Agent": "EquityResearch/1.0",
                                            "Referer": "https://www.nseindia.com"}, timeout=15)
            data = r.json()
            rows = []
            for item in data:
                rows.append({
                    "date":       item.get("date"),
                    "fii_net_cr": float(str(item.get("fiinet","0")).replace(",","")),
                    "dii_net_cr": float(str(item.get("diinet","0")).replace(",","")),
                })
            df = pd.DataFrame(rows)
            df["date"] = pd.to_datetime(df["date"], dayfirst=True).dt.date
            return df.sort_values("date").reset_index(drop=True)
        except Exception as e:
            log.warning(f"FII/DII flow fetch failed: {e}")
            return pd.DataFrame()

    def fetch_all_snapshot(self) -> Dict[str, Optional[float]]:
        """Latest values for all key global factors."""
        snapshot = {}
        fred_ids = {
            "brent_crude": "DCOILBRENTEU",
            "gold":        "GOLDAMGBD228NLBM",
            "vix":         "VIXCLS",
            "us_10y":      "DGS10",
            "fed_funds":   "FEDFUNDS",
            "dxy":         "DTWEXBGS",
            "usd_inr":     "DEXINUS",
        }
        for name, sid in fred_ids.items():
            snapshot[name] = self.macro.latest_value(sid)
        return snapshot
