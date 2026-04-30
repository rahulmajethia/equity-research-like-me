"""analytics/macro/regime_detector.py — Growth/inflation/rates regime classifier."""
from __future__ import annotations
import datetime as dt
from dataclasses import dataclass, field
from typing import Optional, List
import numpy as np
import pandas as pd
from utils.logger import get_logger

log = get_logger(__name__)

REGIMES = ["bull","bear","correction","sideways","rate_hike","stagflation","recovery"]

BEST_SECTORS = {
    "bull":        ["IT","Consumer Discretionary","Metals","Real Estate"],
    "bear":        ["FMCG","Pharma","IT Services (defensive)","Utilities"],
    "rate_hike":   ["Banking (NIM expansion)","FMCG","IT","Insurance"],
    "stagflation": ["Energy","Gold","Agriculture","Healthcare"],
    "correction":  ["Large Cap","Dividend Yield","PSU Banks"],
    "recovery":    ["Auto","Cement","Capital Goods","Real Estate"],
    "sideways":    ["IT","FMCG","Private Banking"],
}

@dataclass
class RegimeResult:
    as_of: dt.date
    regime: str
    confidence: float
    duration_months: int = 0
    best_sectors: List[str] = field(default_factory=list)
    worst_sectors: List[str] = field(default_factory=list)
    narrative: str = ""


class RegimeDetector:

    def detect(self, index_prices: Optional[pd.DataFrame] = None,
                vix: Optional[float] = None,
                rate_change_bps: Optional[float] = None,
                cpi_pct: Optional[float] = None,
                gdp_growth_pct: Optional[float] = None) -> RegimeResult:

        # Defaults if no data
        vix  = vix  or 15.0
        cpi  = cpi_pct  or 4.5
        rate = rate_change_bps or 0

        r6m = r3m = 0.0
        if index_prices is not None and not index_prices.empty:
            closes = index_prices.sort_values("date")["close"].values
            if len(closes) >= 126:
                r6m = (closes[-1]/closes[-126]-1)*100
            if len(closes) >= 63:
                r3m = (closes[-1]/closes[-63]-1)*100

        # Classification
        if rate > 75 and cpi > 6:              regime = "stagflation"
        elif rate > 75:                         regime = "rate_hike"
        elif r6m < -20 or (vix > 30 and r3m < -10): regime = "bear"
        elif r3m < -10 and vix > 22:            regime = "correction"
        elif r6m < -5 and gdp_growth_pct and gdp_growth_pct < 4: regime = "correction"
        elif r6m > 15 and vix < 18:             regime = "bull"
        elif r6m > 5 and gdp_growth_pct and gdp_growth_pct > 6:  regime = "recovery"
        else:                                   regime = "sideways"

        conf = 0.85 if (vix > 28 or abs(r3m) > 15) else 0.65

        best  = BEST_SECTORS.get(regime, [])
        worst = [s for s in ["Metals","Real Estate","Autos"] if s not in best][:2]

        return RegimeResult(
            as_of=dt.date.today(), regime=regime, confidence=round(conf,2),
            best_sectors=best, worst_sectors=worst,
            narrative=f"Current regime: {regime.upper()} (conf {conf:.0%}). "
                      f"Best positioned: {', '.join(best[:2])}.",
        )
