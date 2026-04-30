"""analytics/risk/downside_scenario_builder.py — What kills the thesis? Structured bear case."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional
from utils.logger import get_logger

log = get_logger(__name__)


@dataclass
class DownsideScenario:
    name: str
    trigger: str
    probability_pct: float
    revenue_impact_pct: float
    pat_impact_pct: float
    price_impact_pct: float
    time_to_materialise: str   # "3M" | "6M" | "1Y" | "2Y+"
    mitigation: str


@dataclass
class DownsideBuildResult:
    ticker: str
    scenarios: List[DownsideScenario] = field(default_factory=list)
    max_drawdown_scenario: Optional[str] = None
    weighted_downside_pct: float = 0.0
    narrative: str = ""


class DownsideScenarioBuilder:

    def build(self, ticker: str, sector: str,
               current_pe: float = 20.0,
               net_debt_to_ebitda: float = 0.0,
               revenue_concentration_top_client_pct: float = 0.0,
               is_regulatory_dependent: bool = False,
               custom_scenarios: Optional[List[dict]] = None) -> DownsideBuildResult:

        scenarios = []

        # Earnings miss
        scenarios.append(DownsideScenario(
            name="Earnings Miss",
            trigger="Revenue miss + margin compression",
            probability_pct=20.0,
            revenue_impact_pct=-8.0, pat_impact_pct=-20.0,
            price_impact_pct=-(current_pe * 0.5 + 15),
            time_to_materialise="3M",
            mitigation="Track monthly revenue proxies, lead indicators",
        ))

        # Client concentration
        if revenue_concentration_top_client_pct > 20:
            scenarios.append(DownsideScenario(
                name="Key Client Loss",
                trigger=f"Top client ({revenue_concentration_top_client_pct:.0f}% revenue) exits",
                probability_pct=8.0,
                revenue_impact_pct=-revenue_concentration_top_client_pct,
                pat_impact_pct=-revenue_concentration_top_client_pct * 1.5,
                price_impact_pct=-35.0, time_to_materialise="6M",
                mitigation="Diversify client base; monitor renewal dates",
            ))

        # Debt stress
        if net_debt_to_ebitda > 2.5:
            scenarios.append(DownsideScenario(
                name="Balance Sheet Stress",
                trigger="Cash flow shortfall + debt refinancing at higher rates",
                probability_pct=10.0,
                revenue_impact_pct=-5.0, pat_impact_pct=-40.0,
                price_impact_pct=-50.0, time_to_materialise="1Y",
                mitigation="Monitor quarterly debt maturity and FCF",
            ))

        # Regulatory
        if is_regulatory_dependent:
            scenarios.append(DownsideScenario(
                name="Regulatory Adverse Action",
                trigger="Price control / ban / license revocation",
                probability_pct=12.0,
                revenue_impact_pct=-20.0, pat_impact_pct=-35.0,
                price_impact_pct=-30.0, time_to_materialise="6M",
                mitigation="Regulatory diversification, compliance investment",
            ))

        if custom_scenarios:
            for cs in custom_scenarios:
                scenarios.append(DownsideScenario(**cs))

        weighted = sum(s.price_impact_pct * s.probability_pct / 100 for s in scenarios)
        worst = min(scenarios, key=lambda x: x.price_impact_pct) if scenarios else None

        return DownsideBuildResult(
            ticker=ticker, scenarios=scenarios,
            max_drawdown_scenario=worst.name if worst else None,
            weighted_downside_pct=round(weighted, 1),
            narrative=(f"Weighted expected downside: {weighted:.1f}%. "
                       f"Worst case: {worst.name if worst else 'N/A'} ({worst.price_impact_pct:.0f}% if worst else 0).")
        )
