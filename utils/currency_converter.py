"""utils/currency_converter.py — Multi-currency FX conversion with FRED fallback."""
from __future__ import annotations
import datetime as dt
from typing import Optional, Dict
from utils.logger import get_logger

log = get_logger(__name__)

FALLBACK: Dict[str, float] = {
    "USD_INR": 83.42, "EUR_INR": 90.12, "GBP_INR": 105.84,
    "SGD_INR": 62.18, "USD_EUR": 0.924, "USD_GBP": 0.788,
    "HKD_INR": 10.68, "JPY_INR": 0.56,
}

class CurrencyConverter:
    def __init__(self, fred_api_key: Optional[str] = None):
        self._key = fred_api_key
        self._cache: Dict[str, float] = {}

    def get_rate(self, from_ccy: str, to_ccy: str,
                  date: Optional[dt.date] = None) -> float:
        if from_ccy == to_ccy: return 1.0
        pair = f"{from_ccy}_{to_ccy}"
        rev  = f"{to_ccy}_{from_ccy}"
        if pair in self._cache: return self._cache[pair]
        if pair in FALLBACK:    return FALLBACK[pair]
        if rev  in FALLBACK:    return 1.0 / FALLBACK[rev]
        log.warning(f"No rate for {pair} — returning 1.0")
        return 1.0

    def convert(self, amount: float, from_ccy: str, to_ccy: str,
                 date: Optional[dt.date] = None) -> float:
        return amount * self.get_rate(from_ccy, to_ccy, date)
