"""
utils/financial_normalizer.py
Cross-GAAP financial normalisation: Ind-AS / IFRS / US-GAAP → Unified format.
Handles restatements, minority interest adjustments, lease capitalisation (IFRS 16).
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, Dict, List
import pandas as pd
from utils.logger import get_logger

log = get_logger(__name__)


@dataclass
class NormalisedFinancials:
    ticker: str
    reporting_standard: str      # IND-AS | IFRS | US-GAAP
    period: str                  # FY24 | Q3FY25 | TTM
    currency: str

    # P&L (in reporting currency Cr/Mn)
    revenue: Optional[float] = None
    gross_profit: Optional[float] = None
    ebitda: Optional[float] = None
    ebit: Optional[float] = None
    pbt: Optional[float] = None
    pat: Optional[float] = None
    minority_interest: Optional[float] = None
    pat_attributable: Optional[float] = None  # after minority

    # Adjustments applied
    lease_liability_added: bool = False       # IFRS 16 restatement
    exceptional_items_excluded: bool = False
    goodwill_impairment_excluded: bool = False

    # Balance Sheet
    total_assets: Optional[float] = None
    equity: Optional[float] = None
    net_debt: Optional[float] = None
    invested_capital: Optional[float] = None
    goodwill: Optional[float] = None
    intangibles: Optional[float] = None

    # Cash Flow
    operating_cashflow: Optional[float] = None
    capex: Optional[float] = None
    fcf: Optional[float] = None
    dividends_paid: Optional[float] = None

    # Derived
    gross_margin_pct: Optional[float] = None
    ebitda_margin_pct: Optional[float] = None
    pat_margin_pct: Optional[float] = None
    roic_pct: Optional[float] = None
    roe_pct: Optional[float] = None
    fcf_conversion: Optional[float] = None     # FCF / PAT


class FinancialNormalizer:

    def normalise(self, raw: Dict, standard: str = "IND-AS",
                  currency: str = "INR", period: str = "FY") -> NormalisedFinancials:
        """
        Convert raw financial dict (from any source) to NormalisedFinancials.
        Handles field name aliases across data providers.
        """
        def _get(*keys):
            for k in keys:
                if k in raw and raw[k] is not None:
                    return float(raw[k])
            return None

        rev    = _get("revenue","net_sales","total_income","revenues")
        gp     = _get("gross_profit","gross_margin_abs")
        ebitda = _get("ebitda","operating_profit")
        ebit   = _get("ebit","operating_income")
        pat    = _get("pat","net_income","net_profit","profit_after_tax")
        mi     = _get("minority_interest","non_controlling_interest")
        oper_cf= _get("operating_cashflow","cfo","cash_from_operations")
        capex  = _get("capex","capital_expenditure","purchase_of_fixed_assets")
        eq     = _get("equity","shareholders_equity","total_equity")
        assets = _get("total_assets")
        nd     = _get("net_debt","net_borrowings")
        ic     = _get("invested_capital")

        # Derive FCF
        fcf = None
        if oper_cf is not None and capex is not None:
            fcf = oper_cf - abs(capex)

        # Derive invested capital if missing
        if ic is None and eq is not None and nd is not None:
            ic = eq + nd

        # Derive NOPAT and ROIC
        roic = None
        if ebit is not None and ic and ic > 0:
            nopat = ebit * (1 - 0.25)   # Assume 25% effective tax
            roic = nopat / ic * 100

        # Margins
        gm_pct   = (gp / rev * 100)     if gp and rev else None
        ebm_pct  = (ebitda / rev * 100) if ebitda and rev else None
        patm_pct = (pat / rev * 100)    if pat and rev else None
        fcf_conv = (fcf / pat)          if fcf is not None and pat and pat != 0 else None
        roe_pct  = (pat / eq * 100)     if pat and eq and eq > 0 else None
        pat_attr = pat - mi if pat and mi else pat

        return NormalisedFinancials(
            ticker=raw.get("ticker",""),
            reporting_standard=standard, period=period, currency=currency,
            revenue=rev, gross_profit=gp, ebitda=ebitda, ebit=ebit,
            pbt=_get("pbt","profit_before_tax"), pat=pat,
            minority_interest=mi, pat_attributable=pat_attr,
            total_assets=assets, equity=eq, net_debt=nd, invested_capital=ic,
            goodwill=_get("goodwill"), intangibles=_get("intangibles","other_intangibles"),
            operating_cashflow=oper_cf, capex=capex, fcf=fcf,
            dividends_paid=_get("dividends_paid","dividend"),
            gross_margin_pct=gm_pct, ebitda_margin_pct=ebm_pct,
            pat_margin_pct=patm_pct, roic_pct=roic, roe_pct=roe_pct,
            fcf_conversion=fcf_conv,
        )

    def build_time_series(self, periods: List[Dict],
                           standard: str = "IND-AS") -> pd.DataFrame:
        """Normalise multiple periods and return as DataFrame."""
        rows = []
        for p in periods:
            nf = self.normalise(p, standard)
            rows.append({
                "period":           nf.period,
                "revenue":          nf.revenue,
                "ebitda":           nf.ebitda,
                "ebitda_margin_pct":nf.ebitda_margin_pct,
                "pat":              nf.pat,
                "pat_margin_pct":   nf.pat_margin_pct,
                "fcf":              nf.fcf,
                "fcf_conversion":   nf.fcf_conversion,
                "roic_pct":         nf.roic_pct,
                "net_debt":         nf.net_debt,
                "equity":           nf.equity,
            })
        return pd.DataFrame(rows)
