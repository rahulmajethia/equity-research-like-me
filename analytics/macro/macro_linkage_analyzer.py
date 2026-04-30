"""
analytics/macro/macro_linkage_analyzer.py
Quantifies a company's sensitivity to macro variables.
Maps macro inputs → P&L impact → valuation impact.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, Dict, List
from utils.logger import get_logger

log = get_logger(__name__)


@dataclass
class MacroSensitivity:
    variable: str               # usd_inr | repo_rate | crude_oil | cpi | us_10y
    direction: str              # +1 or -1 per unit move
    unit: str                   # % | bps | $/bbl
    revenue_impact_pct: float   # % change in revenue per unit move
    ebitda_impact_pct: float    # % change in EBITDA per unit move
    pat_impact_pct: float
    narrative: str = ""


@dataclass
class MacroLinkageResult:
    ticker: str
    sector: str
    sensitivities: List[MacroSensitivity] = field(default_factory=list)
    macro_positioning_score: float = 50.0   # 0–100 (current macro tailwinds)
    top_risk: Optional[str] = None
    top_tailwind: Optional[str] = None
    narrative: str = ""


# Sector-level macro sensitivity templates
SECTOR_TEMPLATES: Dict[str, List[Dict]] = {
    "IT": [
        {"var":"usd_inr",  "unit":"₹/USD",  "rev":+0.6, "ebitda":+1.2, "pat":+1.5,
         "note":"IT exports priced in USD; INR depreciation directly boosts revenue in INR terms."},
        {"var":"us_gdp",   "unit":"% GDP",  "rev":+2.0, "ebitda":+2.5, "pat":+3.0,
         "note":"US tech spending correlates with US GDP growth; slowdown = deal deferrals."},
        {"var":"h1b_visa",  "unit":"policy", "rev":-0.5, "ebitda":-1.5, "pat":-2.0,
         "note":"Visa restrictions increase onsite staffing costs."},
    ],
    "PHARMA": [
        {"var":"usd_inr",  "unit":"₹/USD",  "rev":+0.4, "ebitda":+0.8, "pat":+1.0,
         "note":"US generic exports ~30-50% of revenue for large pharma."},
        {"var":"usd_price_erosion","unit":"%","rev":-0.5,"ebitda":-0.8,"pat":-1.0,
         "note":"US generic price erosion ~8-12%/yr reduces US business profitability."},
        {"var":"api_prices","unit":"%",      "rev":0.0,  "ebitda":-0.5, "pat":-0.6,
         "note":"API (active pharma ingredient) input cost — mostly China-sourced."},
    ],
    "BANKING": [
        {"var":"repo_rate","unit":"bps",    "rev":+0.3, "ebitda":+0.3, "pat":+0.5,
         "note":"Rate hike expands NIM for liability-heavy banks with MCLR-linked assets."},
        {"var":"credit_growth","unit":"%",  "rev":+0.8, "ebitda":+0.8, "pat":+1.0,
         "note":"Loan book growth directly drives NII and fee income."},
        {"var":"gnpa_ratio","unit":"%",     "rev":0.0,  "ebitda":-1.5, "pat":-2.5,
         "note":"Rising NPAs increase credit cost and compress PAT."},
    ],
    "FMCG": [
        {"var":"rural_income","unit":"%",   "rev":+0.6, "ebitda":+0.6, "pat":+0.8,
         "note":"Rural volume growth tied to farm income and MSP."},
        {"var":"crude_palm_oil","unit":"₹/kg","rev":0.0,"ebitda":-0.4,"pat":-0.5,
         "note":"Key raw material for soaps, edible oils, skin care."},
        {"var":"cpi",         "unit":"%",   "rev":+0.4, "ebitda":-0.2,"pat":-0.3,
         "note":"Inflation allows price hikes but also raises input costs."},
    ],
    "AUTO": [
        {"var":"steel_prices","unit":"%",   "rev":0.0,  "ebitda":-0.4,"pat":-0.5,
         "note":"Steel ~8-12% of vehicle cost; price spikes squeeze margins."},
        {"var":"fuel_prices", "unit":"%",   "rev":-0.3, "ebitda":-0.3,"pat":-0.4,
         "note":"High fuel cost reduces consumer demand for vehicles."},
        {"var":"repo_rate",   "unit":"bps", "rev":-0.2, "ebitda":-0.2,"pat":-0.3,
         "note":"Higher interest rates raise auto loan EMIs, dampening demand."},
    ],
    "METALS": [
        {"var":"lme_aluminium","unit":"%",  "rev":+0.8, "ebitda":+1.5,"pat":+2.0,
         "note":"Revenue highly correlated to LME commodity prices."},
        {"var":"coking_coal",  "unit":"%",  "rev":0.0,  "ebitda":-0.6,"pat":-0.8,
         "note":"Primary input cost for steel producers."},
        {"var":"china_demand", "unit":"%",  "rev":+0.5, "ebitda":+0.8,"pat":+1.0,
         "note":"China accounts for >50% of global metal consumption."},
    ],
    "ENERGY": [
        {"var":"brent_crude", "unit":"$/bbl","rev":+1.0,"ebitda":+1.2,"pat":+1.5,
         "note":"Direct revenue correlation for upstream oil & gas."},
        {"var":"usd_inr",    "unit":"₹/USD","rev":+0.3,"ebitda":+0.4,"pat":+0.5,
         "note":"Import bill higher in INR with depreciation."},
    ],
    "CEMENT": [
        {"var":"infra_spend",  "unit":"%",  "rev":+0.6, "ebitda":+0.8,"pat":+1.0,
         "note":"Government infrastructure capex drives cement demand."},
        {"var":"coal_prices",  "unit":"%",  "rev":0.0,  "ebitda":-0.5,"pat":-0.7,
         "note":"Energy (coal/petcoke) is ~30% of cement production cost."},
        {"var":"diesel",       "unit":"%",  "rev":0.0,  "ebitda":-0.2,"pat":-0.3,
         "note":"Freight cost component."},
    ],
}


class MacroLinkageAnalyzer:

    def analyse(self, ticker: str, sector: str,
                 macro_snapshot: Optional[Dict[str, float]] = None,
                 revenue_usd_pct: float = 0.0,
                 input_commodity_exposure: Optional[Dict[str, float]] = None) -> MacroLinkageResult:
        """
        macro_snapshot: current values of macro variables
        revenue_usd_pct: % of revenue in USD
        input_commodity_exposure: {commodity: % of COGS}
        """
        template = SECTOR_TEMPLATES.get(sector.upper(), SECTOR_TEMPLATES.get("FMCG", []))

        sensitivities = []
        for t in template:
            sensitivities.append(MacroSensitivity(
                variable=t["var"], direction=+1,
                unit=t["unit"],
                revenue_impact_pct=t["rev"],
                ebitda_impact_pct=t["ebitda"],
                pat_impact_pct=t["pat"],
                narrative=t["note"],
            ))

        # Override with company-specific USD exposure
        if revenue_usd_pct > 0:
            for s in sensitivities:
                if s.variable == "usd_inr":
                    s.revenue_impact_pct = revenue_usd_pct * 0.01
                    s.narrative += f" (This company: {revenue_usd_pct:.0f}% USD revenue)"

        # Score current macro positioning
        score = 50.0
        top_risk = top_tail = None

        if macro_snapshot:
            usd_inr = macro_snapshot.get("usd_inr", 83)
            if sector.upper() in ("IT","PHARMA") and usd_inr > 84:
                score += 10; top_tail = "USD/INR above 84 → tailwind for exports"
            elif sector.upper() == "FMCG" and macro_snapshot.get("india_cpi", 5) < 4:
                score += 8; top_tail = "Low inflation → positive rural demand"

            brent = macro_snapshot.get("brent", 80)
            if sector.upper() == "ENERGY" and brent > 90:
                score += 12; top_tail = "High crude → upstream revenue tailwind"
            elif sector.upper() in ("AUTO","CEMENT","FMCG") and brent > 90:
                score -= 8; top_risk = "High crude → input cost headwind"

        return MacroLinkageResult(
            ticker=ticker, sector=sector,
            sensitivities=sensitivities,
            macro_positioning_score=round(min(100, max(0, score)), 1),
            top_risk=top_risk, top_tailwind=top_tail,
            narrative=self._narrative(sector, sensitivities, score),
        )

    def _narrative(self, sector, sensitivities, score) -> str:
        top = sorted(sensitivities, key=lambda x: abs(x.pat_impact_pct), reverse=True)[:2]
        drivers = [f"{s.variable} ({s.pat_impact_pct:+.1f}% PAT per unit)" for s in top]
        return (f"Top macro drivers for {sector}: {'; '.join(drivers)}. "
                f"Current macro positioning score: {score:.0f}/100.")
