"""analytics/fundamentals/moat_analyzer.py — 5-dimension competitive moat scoring for a single company."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, List
from utils.logger import get_logger

log = get_logger(__name__)

WEIGHTS = {"pricing": 0.30, "switching": 0.25, "network": 0.15, "cost": 0.20, "intangible": 0.10}


@dataclass
class MoatResult:
    ticker: str
    moat_score: float          # 0–10
    moat_width: str            # Wide | Narrow | None
    pricing_power_score: float
    switching_cost_score: float
    network_effect_score: float
    cost_advantage_score: float
    intangible_score: float
    # Evidence
    gross_margin_3y: Optional[List[float]] = None
    revenue_retention_pct: Optional[float] = None
    rnd_to_revenue_pct: Optional[float] = None
    market_share_pct: Optional[float] = None
    brand_value_to_sales: Optional[float] = None
    flags: List[str] = field(default_factory=list)
    moat_narrative: str = ""


class MoatAnalyzer:

    def score(self, ticker: str,
               gross_margins_3y: Optional[List[float]] = None,
               revenue_retention_pct: Optional[float] = None,
               contract_type: str = "transactional",
               user_growth_pct: Optional[float] = None,
               revenue_cagr: Optional[float] = None,
               opex_cagr: Optional[float] = None,
               rnd_to_revenue_pct: Optional[float] = None,
               brand_value_to_sales: Optional[float] = None,
               market_share_pct: Optional[float] = None,
               sector: str = "") -> MoatResult:

        pp  = self._pricing(gross_margins_3y)
        sc  = self._switching(revenue_retention_pct, contract_type)
        ne  = self._network(user_growth_pct, sector)
        ca  = self._cost(revenue_cagr, opex_cagr)
        ia  = self._intangible(rnd_to_revenue_pct, brand_value_to_sales)

        score = (pp*WEIGHTS["pricing"] + sc*WEIGHTS["switching"] +
                 ne*WEIGHTS["network"] + ca*WEIGHTS["cost"] + ia*WEIGHTS["intangible"])

        width = "Wide" if score >= 7.5 else ("Narrow" if score >= 5.0 else "None")

        flags = []
        if gross_margins_3y and len(gross_margins_3y) >= 2:
            if gross_margins_3y[-1] < gross_margins_3y[0] - 3:
                flags.append("MARGIN_EROSION")

        narrative = self._narrative(width, pp, sc, ne, ca, ia, sector)

        return MoatResult(
            ticker=ticker, moat_score=round(score, 2), moat_width=width,
            pricing_power_score=pp, switching_cost_score=sc,
            network_effect_score=ne, cost_advantage_score=ca, intangible_score=ia,
            gross_margin_3y=gross_margins_3y, revenue_retention_pct=revenue_retention_pct,
            rnd_to_revenue_pct=rnd_to_revenue_pct, market_share_pct=market_share_pct,
            brand_value_to_sales=brand_value_to_sales, flags=flags, moat_narrative=narrative,
        )

    def _pricing(self, margins: Optional[List[float]]) -> float:
        if not margins: return 5.0
        avg = sum(margins) / len(margins)
        trend = margins[-1] - margins[0] if len(margins) >= 2 else 0
        base = (9.0 if avg >= 60 else 7.5 if avg >= 40 else 5.5 if avg >= 25 else 3.5 if avg >= 10 else 2.0)
        return min(10, max(0, base + (1.5 if trend > 3 else -2.0 if trend < -3 else 0)))

    def _switching(self, retention: Optional[float], contract: str) -> float:
        score = 5.0
        if retention:
            score = (9.5 if retention >= 120 else 8.0 if retention >= 105 else
                     6.5 if retention >= 95 else 4.5 if retention >= 85 else 2.5)
        adj = {"recurring_subscription": 1.0, "recurring_maintenance": 0.5,
               "transactional": -1.5, "project": -0.5}.get(contract, 0)
        return min(10, max(0, score + adj))

    def _network(self, user_growth: Optional[float], sector: str) -> float:
        platform_sectors = {"IT", "FINTECH", "ECOMMERCE", "MEDIA"}
        if sector.upper() not in platform_sectors and user_growth is None:
            return 3.0
        if user_growth is None: return 4.0
        return (9.0 if user_growth >= 50 else 7.5 if user_growth >= 25 else
                6.0 if user_growth >= 10 else 4.5 if user_growth >= 0 else 2.5)

    def _cost(self, rev_cagr: Optional[float], opex_cagr: Optional[float]) -> float:
        if rev_cagr is None or opex_cagr is None: return 5.0
        leverage = rev_cagr - opex_cagr
        return (9.0 if leverage >= 8 else 7.5 if leverage >= 4 else
                6.0 if leverage >= 1 else 4.5 if leverage >= -2 else max(0, 3.0 + leverage/3))

    def _intangible(self, rnd: Optional[float], brand: Optional[float]) -> float:
        score = 4.0
        if rnd:
            score = (8.5 if rnd >= 15 else 7.0 if rnd >= 8 else 6.0 if rnd >= 4 else 5.0 if rnd >= 1 else 3.5)
        if brand and brand >= 0.3:
            score = min(10, score + 1.5)
        return score

    def _narrative(self, width, pp, sc, ne, ca, ia, sector) -> str:
        drivers = []
        if pp >= 7: drivers.append("strong pricing power")
        if sc >= 7: drivers.append("high switching costs")
        if ne >= 7: drivers.append("network effects")
        if ca >= 7: drivers.append("cost advantages")
        if ia >= 7: drivers.append("intangible assets")
        if not drivers: return f"No meaningful moat detected. Competitive position is weak."
        return (f"{width} moat driven by {', '.join(drivers)}. "
                f"{'Durable 10+ year advantage.' if width == 'Wide' else 'Advantage sustainable 5-10 years.'}")
