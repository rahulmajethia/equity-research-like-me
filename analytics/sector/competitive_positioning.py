"""analytics/sector/competitive_positioning.py — Market share, pricing power, supply chain position."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, List
from utils.logger import get_logger

log = get_logger(__name__)


@dataclass
class CompetitivePositioningResult:
    ticker: str
    market_share_pct: Optional[float]
    market_share_trend: str             # gaining | stable | losing
    pricing_power: str                  # strong | moderate | weak
    cost_position: str                  # lowest | average | high_cost
    differentiation_score: float        # 0–10
    competitive_intensity: str          # low | moderate | high | very_high
    positioning_score: float            # 0–100
    strategic_advantages: List[str] = field(default_factory=list)
    strategic_vulnerabilities: List[str] = field(default_factory=list)
    narrative: str = ""


class CompetitivePositioningAnalyzer:

    def analyse(self, ticker: str, sector: str,
                 market_share_pct: Optional[float] = None,
                 market_share_3y_ago: Optional[float] = None,
                 gross_margin_vs_peers_pct: float = 0.0,  # company - peer avg
                 ebitda_margin_vs_peers_pct: float = 0.0,
                 revenue_growth_vs_peers_pct: float = 0.0,
                 moat_score: float = 5.0,
                 customer_concentration_pct: float = 20.0) -> CompetitivePositioningResult:

        # Market share trend
        if market_share_pct and market_share_3y_ago:
            delta = market_share_pct - market_share_3y_ago
            ms_trend = "gaining" if delta > 0.5 else "losing" if delta < -0.5 else "stable"
        else:
            ms_trend = "stable"

        # Pricing power from margin vs peers
        pricing = ("strong" if gross_margin_vs_peers_pct > 3 else
                    "moderate" if gross_margin_vs_peers_pct > -2 else "weak")

        # Cost position
        cost = ("lowest" if ebitda_margin_vs_peers_pct > 3 else
                 "average" if ebitda_margin_vs_peers_pct > -2 else "high_cost")

        # Competitive intensity by sector
        intensity_map = {
            "IT": "high", "BANKING": "high", "FMCG": "moderate",
            "PHARMA": "moderate", "CEMENT": "moderate", "SPECIALTY_CHEM": "low",
            "METALS": "very_high", "RETAIL": "very_high",
        }
        intensity = intensity_map.get(sector.upper(), "moderate")

        # Scoring
        score = 50.0
        score += {"gaining": 10, "stable": 0, "losing": -15}.get(ms_trend, 0)
        score += {"strong": 12, "moderate": 0, "weak": -12}.get(pricing, 0)
        score += {"lowest": 10, "average": 0, "high_cost": -10}.get(cost, 0)
        score += (moat_score - 5) * 3
        score += max(-10, min(10, revenue_growth_vs_peers_pct))
        if customer_concentration_pct > 30: score -= 10

        score = min(100, max(0, score))

        advantages, vulnerabilities = [], []
        if ms_trend == "gaining":   advantages.append("Market share gains")
        if pricing == "strong":     advantages.append("Superior pricing power")
        if moat_score >= 7:         advantages.append("Wide competitive moat")
        if ms_trend == "losing":    vulnerabilities.append("Losing market share")
        if cost == "high_cost":     vulnerabilities.append("Cost disadvantage vs peers")
        if customer_concentration_pct > 30: vulnerabilities.append("Client concentration risk")

        return CompetitivePositioningResult(
            ticker=ticker, market_share_pct=market_share_pct,
            market_share_trend=ms_trend, pricing_power=pricing,
            cost_position=cost, differentiation_score=round(moat_score, 1),
            competitive_intensity=intensity,
            positioning_score=round(score, 1),
            strategic_advantages=advantages, strategic_vulnerabilities=vulnerabilities,
            narrative=(f"{ticker}: {ms_trend} market share, {pricing} pricing power, "
                       f"{cost} cost structure. Competitive intensity: {intensity}. "
                       f"Positioning score: {score:.0f}/100.")
        )
