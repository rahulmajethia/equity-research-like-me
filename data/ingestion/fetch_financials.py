"""
data/ingestion/fetch_financials.py
Fetch 10-year P&L, Balance Sheet, Cash Flow — quarterly + annual.
Sources: Screener.in (India, free) → yfinance → Bloomberg/Refinitiv (licensed).
Outputs normalised NormalisedFinancials objects via financial_normalizer.
"""
from __future__ import annotations
import time, datetime as dt
from typing import Optional, Dict, List
import requests
import pandas as pd
from utils.logger import get_logger, audit_log, timed
from utils.financial_normalizer import FinancialNormalizer, NormalisedFinancials

log = get_logger(__name__)
normalizer = FinancialNormalizer()


class FinancialsFetcher:

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "EquityResearch/1.0"})

    @timed
    def fetch_annual(self, symbol: str, years: int = 10,
                      exchange: str = "NSE") -> pd.DataFrame:
        """Fetch annual financials. Returns normalised DataFrame."""
        raw = self._screener_annual(symbol) if exchange in ("NSE","BSE") else []
        if not raw:
            raw = self._yfinance_annual(symbol, exchange)
        if not raw:
            log.warning(f"No annual financials for {symbol}")
            return pd.DataFrame()
        df = normalizer.build_time_series(raw[:years])
        audit_log("financials_fetcher", "annual_financials", len(df), ticker=symbol)
        return df

    @timed
    def fetch_quarterly(self, symbol: str, quarters: int = 12,
                         exchange: str = "NSE") -> pd.DataFrame:
        """Fetch quarterly financials. Returns normalised DataFrame."""
        raw = self._screener_quarterly(symbol) if exchange in ("NSE","BSE") else []
        if not raw:
            raw = self._yfinance_quarterly(symbol, exchange)
        if not raw:
            return pd.DataFrame()
        df = normalizer.build_time_series(raw[:quarters])
        audit_log("financials_fetcher", "quarterly_financials", len(df), ticker=symbol)
        return df

    def _screener_annual(self, symbol: str) -> List[Dict]:
        """Parse Screener.in annual P&L and balance sheet."""
        try:
            url = f"https://www.screener.in/company/{symbol}/consolidated/"
            r = self.session.get(url, timeout=20)
            if r.status_code != 200:
                return []
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(r.text, "html.parser")
            return self._parse_screener_table(soup, "profit-loss")
        except Exception as e:
            log.warning(f"Screener annual failed for {symbol}: {e}")
            return []

    def _screener_quarterly(self, symbol: str) -> List[Dict]:
        try:
            url = f"https://www.screener.in/company/{symbol}/consolidated/"
            r = self.session.get(url, timeout=20)
            if r.status_code != 200:
                return []
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(r.text, "html.parser")
            return self._parse_screener_table(soup, "quarters")
        except Exception as e:
            log.warning(f"Screener quarterly failed for {symbol}: {e}")
            return []

    def _parse_screener_table(self, soup, section_id: str) -> List[Dict]:
        """Parse a Screener.in financial table into list of period dicts."""
        section = soup.find("section", id=section_id)
        if not section:
            return []
        table = section.find("table")
        if not table:
            return []
        headers = [th.get_text(strip=True) for th in table.find("thead").find_all("th")]
        periods = headers[1:]   # first header is the label column
        rows_data: Dict[str, List] = {}
        for row in table.find("tbody").find_all("tr"):
            cells = row.find_all("td")
            if not cells:
                continue
            label = cells[0].get_text(strip=True).lower().replace(" ","_").replace("/","_")
            vals = []
            for cell in cells[1:]:
                txt = cell.get_text(strip=True).replace(",","")
                try:    vals.append(float(txt))
                except: vals.append(None)
            rows_data[label] = vals

        result = []
        for i, period in enumerate(periods):
            rec = {"period": period}
            for label, vals in rows_data.items():
                rec[label] = vals[i] if i < len(vals) else None
            # Alias common Screener labels
            rec["revenue"]  = rec.get("sales") or rec.get("net_sales") or rec.get("revenue")
            rec["ebitda"]   = rec.get("operating_profit") or rec.get("ebitda")
            rec["pat"]      = rec.get("net_profit") or rec.get("profit_after_tax")
            result.append(rec)
        return result

    def _yfinance_annual(self, symbol: str, exchange: str) -> List[Dict]:
        try:
            import yfinance as yf
            from config.exchange_map import EXCHANGE_MAP  # type: ignore
            suffix = {"NSE":".NS","BSE":".BO","NYSE":"","NASDAQ":"","LSE":".L"}.get(exchange,"")
            tk = yf.Ticker(symbol + suffix)
            inc = tk.financials
            cf  = tk.cashflow
            bs  = tk.balance_sheet
            if inc is None or inc.empty:
                return []
            result = []
            for col in inc.columns:
                period = str(col.date()) if hasattr(col, 'date') else str(col)
                rec = {"period": period,
                       "revenue":    inc.loc["Total Revenue", col]         if "Total Revenue" in inc.index else None,
                       "gross_profit":inc.loc["Gross Profit", col]         if "Gross Profit" in inc.index else None,
                       "ebitda":     inc.loc["EBITDA", col]                if "EBITDA" in inc.index else None,
                       "ebit":       inc.loc["EBIT", col]                  if "EBIT" in inc.index else None,
                       "pat":        inc.loc["Net Income", col]            if "Net Income" in inc.index else None,
                       "total_assets":bs.loc["Total Assets", col]          if not bs.empty and "Total Assets" in bs.index else None,
                       "equity":     bs.loc["Total Equity Gross Minority Interest", col] if not bs.empty and "Total Equity Gross Minority Interest" in bs.index else None,
                       "operating_cashflow": cf.loc["Total Cash From Operating Activities", col] if not cf.empty and "Total Cash From Operating Activities" in cf.index else None,
                       "capex":      cf.loc["Capital Expenditures", col]  if not cf.empty and "Capital Expenditures" in cf.index else None,
                }
                result.append(rec)
            return result
        except Exception as e:
            log.warning(f"yfinance financials failed for {symbol}: {e}")
            return []

    def _yfinance_quarterly(self, symbol: str, exchange: str) -> List[Dict]:
        try:
            import yfinance as yf
            suffix = {"NSE":".NS","BSE":".BO","NYSE":"","NASDAQ":"","LSE":".L"}.get(exchange,"")
            tk = yf.Ticker(symbol + suffix)
            inc = tk.quarterly_financials
            if inc is None or inc.empty:
                return []
            result = []
            for col in inc.columns:
                period = str(col.date()) if hasattr(col, 'date') else str(col)
                rec = {"period": period,
                       "revenue": inc.loc["Total Revenue",col] if "Total Revenue" in inc.index else None,
                       "pat":     inc.loc["Net Income",col]     if "Net Income" in inc.index else None}
                result.append(rec)
            return result
        except Exception as e:
            log.warning(f"yfinance quarterly failed for {symbol}: {e}")
            return []
