"""analytics/sector/porter_five_forces.py — Systematic Porter's Five Forces scoring."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, List
from utils.logger import get_logger

log = get_logger(__name__)

@dataclass
class PorterResult:
    sector: str
    ticker: str
    rivalry_score: float           # 0–10 (lower = less rivalry = better)
    supplier_power_score: float
    buyer_power_score: float
    new_entrant_threat: float
    substitution_threat: float
    overall_attractiveness: float  # 0–100 (higher = more attractive industry)
    verdict: str
    narrative: str = ""

SECTOR_PORTER: dict = {
    "IT": dict(rivalry=6,supplier=3,buyer=7,entrant=4,sub=5),
    "PHARMA": dict(rivalry=5,supplier=4,buyer=5,entrant=3,sub=4),
    "BANKING": dict(rivalry=7,supplier=2,buyer=5,entrant=3,sub=6),
    "FMCG": dict(rivalry=6,supplier=5,buyer=4,entrant=4,sub=5),
    "SPECIALTY_CHEM": dict(rivalry=4,supplier=4,buyer=4,entrant=3,sub=3),
    "CEMENT": dict(rivalry=6,supplier=5,buyer=5,entrant=3,sub=3),
    "METALS": dict(rivalry=8,supplier=6,buyer=7,entrant=4,sub=5),
    "AUTO": dict(rivalry=7,supplier=6,buyer=6,entrant=3,sub=7),
}

class PorterFiveForcesAnalyzer:

    def analyse(self, sector: str, ticker: str,
                 custom_scores: Optional[dict] = None) -> PorterResult:
        base = SECTOR_PORTER.get(sector.upper(), dict(rivalry=6,supplier=5,buyer=5,entrant=5,sub=5))
        s = custom_scores or base
        # Attractiveness: lower force scores → better industry structure
        avg_force = (s["rivalry"]+s["supplier"]+s["buyer"]+s["entrant"]+s["sub"]) / 5
        attractiveness = round((10 - avg_force) / 10 * 100, 1)
        verdict = ("Attractive" if attractiveness >= 60 else "Moderate" if attractiveness >= 40 else "Unattractive")
        narrative = (f"{sector} Porter analysis: Rivalry {s['rivalry']}/10, Supplier power {s['supplier']}/10, "
                     f"Buyer power {s['buyer']}/10, New entrant threat {s['entrant']}/10, "
                     f"Substitution {s['sub']}/10. Industry attractiveness: {attractiveness:.0f}/100 ({verdict}).")
        return PorterResult(
            sector=sector, ticker=ticker,
            rivalry_score=s["rivalry"], supplier_power_score=s["supplier"],
            buyer_power_score=s["buyer"], new_entrant_threat=s["entrant"],
            substitution_threat=s["sub"], overall_attractiveness=attractiveness,
            verdict=verdict, narrative=narrative)
