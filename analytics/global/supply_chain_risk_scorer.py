"""analytics/global/supply_chain_risk_scorer.py — Geographic concentration, single-source dependency."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional
from utils.logger import get_logger

log = get_logger(__name__)


@dataclass
class SupplyChainRiskResult:
    ticker: str
    concentration_score: float    # 0–100 (higher = more concentrated = more risk)
    china_dependency_pct: float
    single_source_components: List[str]
    geographic_hhi: float         # Herfindahl index of sourcing geography
    resilience_score: float       # 0–100 (higher = more resilient)
    flags: List[str] = field(default_factory=list)
    narrative: str = ""


class SupplyChainRiskScorer:

    def score(self, ticker: str,
               sourcing_geography: Optional[Dict[str, float]] = None,
               single_source_items: Optional[List[str]] = None,
               china_dependency_pct: float = 0.0,
               inventory_days: float = 45.0,
               alternate_supplier_count: int = 2) -> SupplyChainRiskResult:

        geo = sourcing_geography or {"China": china_dependency_pct, "India": 100 - china_dependency_pct}
        hhi = sum((v/100)**2 for v in geo.values())
        china_dep = geo.get("China", china_dependency_pct)

        conc = hhi * 100
        flags = []
        if china_dep > 50:       flags.append("HIGH_CHINA_DEPENDENCY")
        if hhi > 0.6:            flags.append("CONCENTRATED_SUPPLY_CHAIN")
        if single_source_items:  flags.append(f"SINGLE_SOURCE_{len(single_source_items)}_ITEMS")
        if inventory_days < 20:  flags.append("THIN_INVENTORY_BUFFER")

        resilience = 100 - conc
        if inventory_days > 60:      resilience = min(100, resilience + 10)
        if alternate_supplier_count >= 3: resilience = min(100, resilience + 10)

        return SupplyChainRiskResult(
            ticker=ticker, concentration_score=round(conc, 1),
            china_dependency_pct=china_dep, geographic_hhi=round(hhi, 3),
            single_source_components=single_source_items or [],
            resilience_score=round(resilience, 1), flags=flags,
            narrative=(f"Supply chain risk: {'HIGH' if conc > 60 else 'MODERATE' if conc > 35 else 'LOW'}. "
                       f"China dependency: {china_dep:.0f}%. "
                       f"{'Diversification recommended.' if flags else 'Resilient sourcing.'}")
        )
