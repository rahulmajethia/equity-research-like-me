"""
analytics/global/commodity_linkage.py
Quantifies commodity price exposure for any company.
Maps input/output commodities → P&L sensitivity → scenario analysis.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, Dict, List
from utils.logger import get_logger

log = get_logger(__name__)

# Default commodity-to-sector mappings
SECTOR_COMMODITY_MAP: Dict[str, Dict[str, float]] = {
    "AUTO":    {"steel": 0.12, "aluminium": 0.06, "rubber": 0.04, "crude_oil": 0.03},
    "CEMENT":  {"coal": 0.25, "petcoke": 0.10, "limestone": 0.05, "diesel": 0.06},
    "FMCG":    {"palm_oil": 0.08, "wheat": 0.06, "sugar": 0.04, "packaging": 0.05},
    "PHARMA":  {"api_china": 0.15, "solvents": 0.05, "packaging": 0.04},
    "METALS":  {"coking_coal": 0.30, "iron_ore": 0.25, "electricity": 0.10},
    "ENERGY":  {"brent_crude": 1.0},
    "AVIATION":{"jet_fuel": 0.35, "usd_inr": 0.20},
    "PAINTS":  {"tio2": 0.15, "crude_derivatives": 0.20, "packaging": 0.05},
    "TYRES":   {"natural_rubber": 0.30, "carbon_black": 0.12, "crude_oil": 0.08},
}


@dataclass
class CommodityExposure:
    commodity: str
    cost_of_revenue_pct: float      # % of COGS this commodity represents
    ebitda_sensitivity_per_10pct: float  # % EBITDA change per 10% commodity price move
    current_price: Optional[float] = None
    price_ytd_change_pct: Optional[float] = None
    current_impact_pct: Optional[float] = None   # YTD impact on EBITDA
    hedged_pct: float = 0.0


@dataclass
class CommodityLinkageResult:
    ticker: str
    sector: str
    exposures: List[CommodityExposure] = field(default_factory=list)
    total_commodity_cost_pct: float = 0.0   # % of revenue in commodity costs
    ebitda_at_risk_pct: float = 0.0         # if all commodities +10%
    net_beneficiary: bool = False           # True if rising commodities help (e.g. metals)
    flags: List[str] = field(default_factory=list)
    narrative: str = ""


class CommodityLinkageAnalyzer:

    def analyse(self, ticker: str, sector: str,
                 custom_exposures: Optional[Dict[str, float]] = None,
                 commodity_prices: Optional[Dict[str, float]] = None,
                 commodity_ytd_changes: Optional[Dict[str, float]] = None,
                 ebitda_margin_pct: float = 20.0,
                 is_producer: bool = False) -> CommodityLinkageResult:
        """
        custom_exposures: override sector defaults {commodity: % of COGS}
        commodity_prices: current spot prices
        commodity_ytd_changes: YTD % price changes
        is_producer: True for metal/energy companies (rising prices help)
        """
        exposures_map = custom_exposures or SECTOR_COMMODITY_MAP.get(sector.upper(), {})
        prices   = commodity_prices or {}
        ytd_chg  = commodity_ytd_changes or {}

        exposures = []
        total_cost_pct = 0.0
        ebitda_at_risk = 0.0
        flags = []

        for commodity, cogs_pct in exposures_map.items():
            total_cost_pct += cogs_pct
            # Sensitivity: if commodity is X% of COGS, and COGS is ~(1 - margin)% of rev,
            # then 10% commodity move → cogs_pct * (1-margin) * 10% of revenue impact
            ebitda_sens = -(cogs_pct * (1 - ebitda_margin_pct/100)) * 10 / ebitda_margin_pct
            if is_producer:
                ebitda_sens = abs(ebitda_sens)

            ytd = ytd_chg.get(commodity, 0)
            current_impact = ebitda_sens * ytd / 10 if ytd else None

            if abs(ebitda_sens) > 5:
                flags.append(f"HIGH_{commodity.upper()}_EXPOSURE")

            exposures.append(CommodityExposure(
                commodity=commodity,
                cost_of_revenue_pct=cogs_pct * 100,
                ebitda_sensitivity_per_10pct=round(ebitda_sens, 2),
                current_price=prices.get(commodity),
                price_ytd_change_pct=ytd if ytd else None,
                current_impact_pct=round(current_impact, 2) if current_impact else None,
                hedged_pct=0.0,
            ))

            if not is_producer:
                ebitda_at_risk += abs(ebitda_sens)

        narrative = self._narrative(ticker, sector, exposures, ebitda_at_risk, is_producer)

        return CommodityLinkageResult(
            ticker=ticker, sector=sector, exposures=exposures,
            total_commodity_cost_pct=round(total_cost_pct * 100, 1),
            ebitda_at_risk_pct=round(ebitda_at_risk, 1),
            net_beneficiary=is_producer,
            flags=flags, narrative=narrative,
        )

    def _narrative(self, ticker, sector, exposures, at_risk, is_producer) -> str:
        top = sorted(exposures, key=lambda x: abs(x.ebitda_sensitivity_per_10pct), reverse=True)[:2]
        top_str = ", ".join(f"{e.commodity} ({e.ebitda_sensitivity_per_10pct:+.1f}% EBITDA/10%)" for e in top)
        if is_producer:
            return f"{ticker} is a commodity producer — rising prices are a tailwind. Top exposure: {top_str}."
        return (f"{ticker} ({sector}) faces commodity cost risk. "
                f"Top exposures: {top_str}. "
                f"Total EBITDA at risk if all inputs +10%: {at_risk:.1f}%.")
