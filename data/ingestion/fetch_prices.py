"""data/ingestion/fetch_prices.py — Daily OHLCV, corporate actions, dividend history."""
from __future__ import annotations
import datetime as dt
from typing import Optional
import pandas as pd
from utils.logger import get_logger, timed

log = get_logger(__name__)

SUFFIXES = {"NSE": ".NS", "BSE": ".BO", "NYSE": "", "NASDAQ": "", "LSE": ".L", "HKEX": ".HK"}


class PriceFetcher:

    @timed
    def fetch_ohlcv(self, symbol: str, exchange: str = "NSE",
                    start: Optional[dt.date] = None,
                    end: Optional[dt.date] = None,
                    period: str = "10y") -> pd.DataFrame:
        """Returns DataFrame(date, open, high, low, close, volume, adj_close)."""
        try:
            import yfinance as yf
            suffix = SUFFIXES.get(exchange, "")
            tk = yf.Ticker(symbol + suffix)
            if start:
                df = tk.history(start=start.isoformat(),
                                end=(end or dt.date.today()).isoformat())
            else:
                df = tk.history(period=period)
            if df.empty:
                return pd.DataFrame()
            df = df.reset_index()
            df.columns = [c.lower().replace(" ", "_") for c in df.columns]
            df["date"] = pd.to_datetime(df["date"]).dt.date
            df = df.rename(columns={"stock_splits": "splits",
                                     "capital_gains": "cap_gains"})
            return df[["date", "open", "high", "low", "close", "volume"]].dropna()
        except Exception as e:
            log.warning(f"Price fetch failed for {symbol}: {e}")
            return pd.DataFrame()

    @timed
    def fetch_dividends(self, symbol: str, exchange: str = "NSE") -> pd.DataFrame:
        try:
            import yfinance as yf
            suffix = SUFFIXES.get(exchange, "")
            divs = yf.Ticker(symbol + suffix).dividends
            if divs is None or divs.empty:
                return pd.DataFrame()
            df = divs.reset_index()
            df.columns = ["date", "dividend"]
            df["date"] = pd.to_datetime(df["date"]).dt.date
            return df
        except Exception as e:
            log.warning(f"Dividend fetch failed for {symbol}: {e}")
            return pd.DataFrame()

    def returns_series(self, prices: pd.DataFrame) -> pd.Series:
        """Daily returns from close prices."""
        if prices.empty or "close" not in prices.columns:
            return pd.Series(dtype=float)
        return prices.set_index("date")["close"].pct_change().dropna()

    def cagr(self, prices: pd.DataFrame, years: float) -> Optional[float]:
        if prices.empty:
            return None
        closes = prices["close"].values
        if len(closes) < 2:
            return None
        return ((closes[-1] / closes[0]) ** (1 / years) - 1) * 100
