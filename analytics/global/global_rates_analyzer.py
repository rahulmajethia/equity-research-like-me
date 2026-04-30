"""analytics/global/global_rates_analyzer.py — US Fed/ECB/BoJ spillover to EM markets."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, Dict, List
from utils.logger import get_logger

log = get_logger(__name__)


@dataclass
class GlobalRatesResult:
    fed_funds_rate: Optional[float]
    us_10y_yield: Optional[float]
    rate_direction: str              # hiking | cutting | pausing
    em_impact: str                   # positive | negative | neutral
    india_bond_yield_impact_bps: float = 0.0
    inr_pressure: str = "neutral"    # depreciating | stable | appreciating
    sector_impacts: Dict[str, str] = field(default_factory=dict)
    narrative: str = ""


class GlobalRatesAnalyzer:

    def analyse(self, fed_funds: Optional[float] = None,
                 us_10y: Optional[float] = None,
                 fed_funds_prev: Optional[float] = None,
                 india_10y: Optional[float] = None) -> GlobalRatesResult:

        direction = "pausing"
        if fed_funds and fed_funds_prev:
            if fed_funds > fed_funds_prev + 0.1:   direction = "hiking"
            elif fed_funds < fed_funds_prev - 0.1: direction = "cutting"

        # EM impact
        em_impact = "neutral"
        if direction == "hiking":
            em_impact = "negative"   # capital outflows from EM
        elif direction == "cutting":
            em_impact = "positive"   # inflows to EM

        # India bond yield: US 10Y move → India 10Y follows ~40%
        india_impact_bps = 0.0
        if us_10y and india_10y:
            spread = india_10y - us_10y
            if spread < 2.5: india_impact_bps = 15   # India yield likely to rise
            elif spread > 3.5: india_impact_bps = -10

        # INR pressure
        inr = "stable"
        if direction == "hiking" and em_impact == "negative": inr = "depreciating"
        elif direction == "cutting":                           inr = "appreciating"

        # Sector impacts
        sector_impacts = {
            "IT":       "positive" if inr == "depreciating" else "neutral",
            "PHARMA":   "positive" if inr == "depreciating" else "neutral",
            "BANKING":  "negative" if direction == "hiking" else "positive",
            "FMCG":     "neutral",
            "METALS":   "negative" if direction == "hiking" else "positive",
            "REALTY":   "negative" if direction == "hiking" else "positive",
        }

        narrative = (
            f"US Fed is {direction}. US 10Y: {us_10y or 'N/A'}%. "
            f"EM outlook: {em_impact}. INR: {inr}. "
            f"India bond yield pressure: {india_impact_bps:+.0f}bps."
        )

        return GlobalRatesResult(
            fed_funds_rate=fed_funds, us_10y_yield=us_10y,
            rate_direction=direction, em_impact=em_impact,
            india_bond_yield_impact_bps=india_impact_bps,
            inr_pressure=inr, sector_impacts=sector_impacts,
            narrative=narrative,
        )
