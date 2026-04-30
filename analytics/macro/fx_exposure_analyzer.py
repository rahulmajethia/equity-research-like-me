"""analytics/macro/fx_exposure_analyzer.py — Quantify FX P&L impact for any company."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, Dict, List
from utils.logger import get_logger

log = get_logger(__name__)


@dataclass
class FXExposureResult:
    ticker: str
    base_currency: str
    revenue_usd_pct: float = 0.0
    revenue_eur_pct: float = 0.0
    revenue_gbp_pct: float = 0.0
    revenue_other_pct: float = 0.0
    cost_usd_pct: float = 0.0      # USD-denominated costs
    net_usd_exposure_pct: float = 0.0   # Net (revenue - cost)
    # Sensitivities
    pat_impact_per_1pct_usd_inr: Optional[float] = None   # % PAT change
    pat_impact_per_1pct_eur_inr: Optional[float] = None
    hedged_pct: float = 0.0        # % of exposure hedged
    hedge_instruments: List[str] = field(default_factory=list)
    flags: List[str] = field(default_factory=list)
    narrative: str = ""


class FXExposureAnalyzer:

    def analyse(self, ticker: str, base_currency: str = "INR",
                 revenue_geography: Optional[Dict[str, float]] = None,
                 cost_geography: Optional[Dict[str, float]] = None,
                 ebitda_margin_pct: float = 20.0,
                 hedged_pct: float = 0.0,
                 hedge_instruments: Optional[List[str]] = None) -> FXExposureResult:
        """
        revenue_geography: {"USD": 45.0, "EUR": 15.0, "INR": 40.0}
        cost_geography:    {"USD": 10.0, "INR": 90.0}
        """
        geo = revenue_geography or {}
        costs = cost_geography or {}

        rev_usd = geo.get("USD", 0)
        rev_eur = geo.get("EUR", 0)
        rev_gbp = geo.get("GBP", 0)
        rev_other = 100 - rev_usd - rev_eur - rev_gbp - geo.get("INR", 0)
        cost_usd = costs.get("USD", 0)
        net_usd = rev_usd - cost_usd

        # PAT sensitivity: 1% USD/INR move impacts revenue proportionally
        # Assuming 40% PAT margin on incremental revenue
        pat_usd = (net_usd / 100) * (ebitda_margin_pct / 100) * 1.0   # % of PAT
        pat_eur = (rev_eur / 100) * (ebitda_margin_pct / 100) * 0.8

        flags = []
        if net_usd > 50 and hedged_pct < 30:
            flags.append("HIGH_UNHEDGED_USD_EXPOSURE")
        if rev_usd > 40:
            flags.append("USD_REVENUE_CONCENTRATION")

        narrative = (
            f"{ticker} has {rev_usd:.0f}% USD, {rev_eur:.0f}% EUR revenue. "
            f"Net USD exposure: {net_usd:.0f}% of revenue. "
            f"1% INR depreciation vs USD → ~{pat_usd:.2f}% PAT uplift. "
            f"Hedging: {hedged_pct:.0f}% covered."
        )

        return FXExposureResult(
            ticker=ticker, base_currency=base_currency,
            revenue_usd_pct=rev_usd, revenue_eur_pct=rev_eur,
            revenue_gbp_pct=rev_gbp, revenue_other_pct=max(0, rev_other),
            cost_usd_pct=cost_usd, net_usd_exposure_pct=net_usd,
            pat_impact_per_1pct_usd_inr=round(pat_usd, 3),
            pat_impact_per_1pct_eur_inr=round(pat_eur, 3),
            hedged_pct=hedged_pct,
            hedge_instruments=hedge_instruments or [],
            flags=flags, narrative=narrative,
        )
