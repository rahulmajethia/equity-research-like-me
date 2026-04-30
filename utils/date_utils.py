"""utils/date_utils.py — Business day utilities, results calendar, ex-date helpers."""
from __future__ import annotations
import datetime as dt
from typing import Optional

# India national holidays (approximate — extend annually)
INDIA_HOLIDAYS_2024_25 = {
    dt.date(2024, 1, 26), dt.date(2024, 3, 25), dt.date(2024, 4, 14),
    dt.date(2024, 4, 17), dt.date(2024, 5, 23), dt.date(2024, 8, 15),
    dt.date(2024, 10, 2), dt.date(2024, 10, 14), dt.date(2024, 11, 1),
    dt.date(2024, 11, 15), dt.date(2024, 12, 25),
    dt.date(2025, 1, 26), dt.date(2025, 3, 14), dt.date(2025, 4, 14),
    dt.date(2025, 4, 18), dt.date(2025, 8, 15), dt.date(2025, 10, 2),
}

def is_business_day(d: dt.date, exchange: str = "NSE") -> bool:
    if d.weekday() >= 5:
        return False
    if exchange in ("NSE", "BSE"):
        return d not in INDIA_HOLIDAYS_2024_25
    return True

def prev_business_day(d: Optional[dt.date] = None, exchange: str = "NSE") -> dt.date:
    d = d or dt.date.today()
    d -= dt.timedelta(days=1)
    while not is_business_day(d, exchange):
        d -= dt.timedelta(days=1)
    return d

def n_business_days_ago(n: int, exchange: str = "NSE") -> dt.date:
    d = dt.date.today()
    count = 0
    while count < n:
        d -= dt.timedelta(days=1)
        if is_business_day(d, exchange):
            count += 1
    return d

def quarter_end(d: Optional[dt.date] = None) -> dt.date:
    d = d or dt.date.today()
    q_ends = [(3, 31), (6, 30), (9, 30), (12, 31)]
    for m, day in q_ends:
        end = dt.date(d.year, m, day)
        if d <= end:
            return end
    return dt.date(d.year + 1, 3, 31)

def fiscal_year(d: Optional[dt.date] = None, country: str = "IN") -> str:
    d = d or dt.date.today()
    if country == "IN":
        if d.month >= 4:
            return f"FY{(d.year+1) % 100:02d}"
        return f"FY{d.year % 100:02d}"
    return str(d.year)

def days_to_results(ticker: str) -> Optional[int]:
    """Stub — production version fetches from NSE results calendar."""
    return None
