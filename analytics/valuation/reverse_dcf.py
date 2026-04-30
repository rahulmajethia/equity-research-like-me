"""analytics/valuation/reverse_dcf.py — What growth rate is the market pricing in?"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional
import numpy as np
from utils.logger import get_logger

log = get_logger(__name__)

@dataclass
class ReverseDCFResult:
    ticker: str
    current_price: float
    implied_growth_rate_pct: float
    explicit_years: int
    wacc_pct: float
    terminal_growth_pct: float
    base_fcf_cr: float
    shares_cr: float
    your_growth_estimate_pct: Optional[float]
    verdict: str    # PRICED_FOR_PERFECTION | REASONABLE | ATTRACTIVE
    narrative: str = ""

class ReverseDCF:
    def calculate(self, ticker: str, current_price: float,
                   base_fcf_cr: float, shares_cr: float,
                   net_debt_cr: float = 0.0, wacc_pct: float = 12.0,
                   terminal_growth_pct: float = 5.0, explicit_years: int = 10,
                   your_growth_estimate_pct: Optional[float] = None) -> ReverseDCFResult:
        """Binary search for implied growth rate."""
        market_cap = current_price * shares_cr
        target_ev  = market_cap + net_debt_cr
        wacc = wacc_pct / 100
        tg   = terminal_growth_pct / 100

        def dcf_ev(g_pct):
            g = g_pct / 100
            fcf = base_fcf_cr
            pv  = 0.0
            for yr in range(1, explicit_years + 1):
                fcf *= (1 + g)
                pv  += fcf / (1 + wacc) ** yr
            tv   = fcf * (1 + tg) / (wacc - tg) if wacc > tg else 0
            pv  += tv / (1 + wacc) ** explicit_years
            return pv

        lo, hi = -10.0, 60.0
        for _ in range(60):
            mid = (lo + hi) / 2
            if dcf_ev(mid) < target_ev: lo = mid
            else: hi = mid
        implied_g = round((lo + hi) / 2, 2)

        if your_growth_estimate_pct is not None:
            gap = implied_g - your_growth_estimate_pct
            verdict = ("PRICED_FOR_PERFECTION" if gap > 8 else
                       "REASONABLE" if abs(gap) <= 5 else "ATTRACTIVE")
        else:
            verdict = "PRICED_FOR_PERFECTION" if implied_g > 25 else "REASONABLE" if implied_g > 10 else "ATTRACTIVE"

        narrative = (f"Market prices in {implied_g:.1f}% FCF CAGR over {explicit_years}Y. "
                     + (f"Your estimate: {your_growth_estimate_pct:.1f}%. Verdict: {verdict}." if your_growth_estimate_pct else ""))

        return ReverseDCFResult(
            ticker=ticker, current_price=current_price,
            implied_growth_rate_pct=implied_g, explicit_years=explicit_years,
            wacc_pct=wacc_pct, terminal_growth_pct=terminal_growth_pct,
            base_fcf_cr=base_fcf_cr, shares_cr=shares_cr,
            your_growth_estimate_pct=your_growth_estimate_pct,
            verdict=verdict, narrative=narrative)
