"""analytics/macro/interest_rate_sensitivity.py — Rate sensitivity for banks, NBFCs, rate-sensitive sectors."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional
from utils.logger import get_logger

log = get_logger(__name__)


@dataclass
class RateSensitivityResult:
    ticker: str
    sector: str
    nim_sensitivity_per_25bps: Optional[float] = None    # NIM change in bps
    pat_sensitivity_per_25bps: Optional[float] = None    # % PAT change
    debt_service_impact_per_25bps: Optional[float] = None
    re_pricing_lag_months: int = 6
    asset_liability_mismatch: str = "neutral"   # asset_sensitive | neutral | liability_sensitive
    verdict: str = ""
    narrative: str = ""


class InterestRateSensitivityAnalyzer:

    def analyse(self, ticker: str, sector: str,
                 floating_rate_assets_pct: float = 50.0,
                 floating_rate_liabilities_pct: float = 50.0,
                 net_debt_cr: float = 0.0,
                 ebitda_cr: float = 0.0,
                 avg_borrowing_cost_pct: float = 8.5) -> RateSensitivityResult:

        gap = floating_rate_assets_pct - floating_rate_liabilities_pct

        if gap > 10:    asm = "asset_sensitive"    # benefits from rate hikes
        elif gap < -10: asm = "liability_sensitive" # hurt by rate hikes
        else:           asm = "neutral"

        # NIM for banks
        nim_sens = None
        if sector.upper() in ("BANKING","NBFC"):
            nim_sens = gap * 0.025   # rough: 1% gap → 2.5bps NIM per 100bps rate move
            nim_sens_25 = nim_sens * 0.25

        # Debt service for corporates
        debt_impact = None
        if net_debt_cr > 0 and ebitda_cr > 0:
            annual_interest_change = net_debt_cr * 0.0025   # 25bps on net debt
            debt_impact = -annual_interest_change / ebitda_cr * 100

        verdict = ("Benefits from rate hikes" if asm == "asset_sensitive" else
                   "Hurt by rate hikes" if asm == "liability_sensitive" else "Neutral")

        return RateSensitivityResult(
            ticker=ticker, sector=sector,
            nim_sensitivity_per_25bps=round(nim_sens*0.25*100, 2) if nim_sens else None,
            pat_sensitivity_per_25bps=round(debt_impact, 2) if debt_impact else None,
            re_pricing_lag_months=6 if sector.upper()=="BANKING" else 3,
            asset_liability_mismatch=asm, verdict=verdict,
            narrative=f"{ticker} is {asm.replace('_',' ')}. {verdict}.",
        )
