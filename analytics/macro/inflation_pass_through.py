"""analytics/macro/inflation_pass_through.py — Input cost vs pricing power vs margin sensitivity."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional
from utils.logger import get_logger

log = get_logger(__name__)

@dataclass
class InflationPassThroughResult:
    ticker: str
    input_cost_inflation_pct: float
    price_hike_taken_pct: float
    pass_through_ratio: float       # price_hike / input_inflation (>1 = full pass-through)
    gross_margin_impact_pct: float  # estimated change in gross margin
    volume_elasticity: str          # inelastic | moderate | elastic
    verdict: str                    # MARGIN_ACCRETIVE | NEUTRAL | MARGIN_DILUTIVE
    narrative: str = ""

class InflationPassThroughAnalyzer:
    def analyse(self, ticker: str, sector: str,
                 input_cost_inflation_pct: float,
                 price_hike_taken_pct: float,
                 input_cost_as_pct_of_revenue: float = 40.0,
                 volume_sensitivity: str = "moderate") -> InflationPassThroughResult:
        ratio = price_hike_taken_pct / input_cost_inflation_pct if input_cost_inflation_pct else 0
        # Gross margin impact: price_hike raises revenue, input cost inflation raises COGS
        gm_impact = price_hike_taken_pct - (input_cost_inflation_pct * input_cost_as_pct_of_revenue / 100)
        verdict = ("MARGIN_ACCRETIVE" if gm_impact > 0.5 else
                   "NEUTRAL" if gm_impact > -0.5 else "MARGIN_DILUTIVE")
        # Elasticity by sector
        elasticity_map = {"FMCG": "moderate", "PHARMA": "inelastic", "CEMENT": "moderate",
                           "METALS": "elastic", "IT": "inelastic", "AUTO": "moderate"}
        elasticity = elasticity_map.get(sector.upper(), volume_sensitivity)
        return InflationPassThroughResult(
            ticker=ticker, input_cost_inflation_pct=input_cost_inflation_pct,
            price_hike_taken_pct=price_hike_taken_pct, pass_through_ratio=round(ratio,2),
            gross_margin_impact_pct=round(gm_impact,2),
            volume_elasticity=elasticity, verdict=verdict,
            narrative=(f"{ticker}: {input_cost_inflation_pct:.1f}% input inflation, "
                       f"{price_hike_taken_pct:.1f}% price hike taken (ratio {ratio:.2f}x). "
                       f"GM impact: {gm_impact:+.1f}pp. {verdict}. "
                       f"Volume demand: {elasticity}."))
