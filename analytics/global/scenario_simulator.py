"""
analytics/global/scenario_simulator.py
Multi-factor macro shock simulator for a single company.
Bull/Base/Bear scenario builder with quantified P&L and valuation impact.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, Dict, List
from utils.logger import get_logger, timed

log = get_logger(__name__)

STANDARD_SCENARIOS = {
    "soft_landing":      {"gdp_delta":+0.5,"rate_delta_bps":-50,"usd_inr_delta":+1,"crude_delta_pct":-10},
    "hard_landing":      {"gdp_delta":-2.0,"rate_delta_bps":+100,"usd_inr_delta":+8,"crude_delta_pct":-25},
    "global_recession":  {"gdp_delta":-4.0,"rate_delta_bps":-200,"usd_inr_delta":+12,"crude_delta_pct":-40},
    "rates_higher_longer":{"gdp_delta":-0.5,"rate_delta_bps":+150,"usd_inr_delta":+5,"crude_delta_pct":+5},
    "china_slowdown":    {"gdp_delta":-1.0,"rate_delta_bps":0,"usd_inr_delta":+3,"crude_delta_pct":-15},
    "crude_spike":       {"gdp_delta":-0.5,"rate_delta_bps":+50,"usd_inr_delta":+6,"crude_delta_pct":+40},
    "inr_depreciation_10pct":{"gdp_delta":0,"rate_delta_bps":+25,"usd_inr_delta":+8,"crude_delta_pct":+5},
    "bull_case":         {"gdp_delta":+1.5,"rate_delta_bps":-75,"usd_inr_delta":-2,"crude_delta_pct":-5},
}


@dataclass
class ScenarioResult:
    name: str
    description: str
    revenue_impact_pct: float
    ebitda_impact_pct: float
    pat_impact_pct: float
    pe_re_rating: float          # Multiple expansion/contraction
    price_impact_pct: float      # Combined earnings + re-rating
    probability_pct: float = 25.0


@dataclass
class ScenarioReport:
    ticker: str
    sector: str
    scenarios: List[ScenarioResult] = field(default_factory=list)
    base_case_pat_cr: Optional[float] = None
    bull_case_upside_pct: float = 0.0
    bear_case_downside_pct: float = 0.0
    expected_value_upside_pct: float = 0.0


class ScenarioSimulator:

    @timed
    def run(self, ticker: str, sector: str,
             base_pat_cr: float,
             macro_sensitivities: Optional[Dict[str, float]] = None,
             current_pe: float = 20.0,
             custom_scenarios: Optional[Dict] = None) -> ScenarioReport:
        """
        macro_sensitivities: {variable: PAT_impact_per_unit}
        """
        sens = macro_sensitivities or self._default_sens(sector)
        scenarios_def = custom_scenarios or STANDARD_SCENARIOS

        results = []
        for name, shocks in scenarios_def.items():
            pat_delta = sum(
                sens.get(var, 0) * val / 100
                for var, val in shocks.items()
            )
            rev_delta = pat_delta * 0.6
            ebitda_delta = pat_delta * 0.8
            # PE re-rating based on growth expectations
            pe_delta = (-2.0 if pat_delta < -10 else
                         1.5 if pat_delta > 10 else
                         -0.5 if pat_delta < 0 else 0.5)
            price_impact = pat_delta + pe_delta * 5

            results.append(ScenarioResult(
                name=name.replace("_", " ").title(),
                description=self._describe(shocks),
                revenue_impact_pct=round(rev_delta, 1),
                ebitda_impact_pct=round(ebitda_delta, 1),
                pat_impact_pct=round(pat_delta, 1),
                pe_re_rating=round(pe_delta, 1),
                price_impact_pct=round(price_impact, 1),
                probability_pct=self._probability(name),
            ))

        bull   = max(r.price_impact_pct for r in results)
        bear   = min(r.price_impact_pct for r in results)
        ev     = sum(r.price_impact_pct * r.probability_pct / 100 for r in results)

        return ScenarioReport(
            ticker=ticker, sector=sector, scenarios=results,
            base_case_pat_cr=base_pat_cr,
            bull_case_upside_pct=round(bull, 1),
            bear_case_downside_pct=round(bear, 1),
            expected_value_upside_pct=round(ev, 1),
        )

    def _default_sens(self, sector: str) -> Dict[str, float]:
        defaults = {
            "IT":     {"gdp_delta": 3.0, "usd_inr_delta": 1.2, "rate_delta_bps": -0.02},
            "PHARMA": {"gdp_delta": 1.0, "usd_inr_delta": 0.8},
            "BANKING":{"gdp_delta": 4.0, "rate_delta_bps": 0.05},
            "FMCG":   {"gdp_delta": 1.5, "crude_delta_pct": -0.3},
            "METALS": {"gdp_delta": 5.0, "china_slowdown": 4.0, "crude_delta_pct": -0.5},
        }
        return defaults.get(sector.upper(), {"gdp_delta": 2.0})

    def _describe(self, shocks: Dict) -> str:
        parts = []
        if shocks.get("gdp_delta"):   parts.append(f"GDP {shocks['gdp_delta']:+.1f}%")
        if shocks.get("rate_delta_bps"): parts.append(f"Rates {shocks['rate_delta_bps']:+.0f}bps")
        if shocks.get("usd_inr_delta"): parts.append(f"INR {shocks['usd_inr_delta']:+.0f}")
        if shocks.get("crude_delta_pct"): parts.append(f"Crude {shocks['crude_delta_pct']:+.0f}%")
        return "; ".join(parts)

    def _probability(self, name: str) -> float:
        p = {"soft_landing": 35, "hard_landing": 15, "global_recession": 8,
              "bull_case": 20, "rates_higher_longer": 22}
        return p.get(name, 15)
