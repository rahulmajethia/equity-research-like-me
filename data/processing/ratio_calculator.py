"""
data/processing/ratio_calculator.py
60+ financial ratios from normalised financials.
Covers: profitability, efficiency, leverage, liquidity, valuation, quality.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional
import pandas as pd
from utils.financial_normalizer import NormalisedFinancials
from utils.logger import get_logger

log = get_logger(__name__)


@dataclass
class FinancialRatios:
    period: str
    # Profitability
    gross_margin_pct:   Optional[float] = None
    ebitda_margin_pct:  Optional[float] = None
    ebit_margin_pct:    Optional[float] = None
    pat_margin_pct:     Optional[float] = None
    roe_pct:            Optional[float] = None
    roce_pct:           Optional[float] = None
    roic_pct:           Optional[float] = None
    roa_pct:            Optional[float] = None
    # Efficiency
    asset_turnover:     Optional[float] = None
    receivables_days:   Optional[float] = None
    inventory_days:     Optional[float] = None
    payables_days:      Optional[float] = None
    cash_conversion_cycle: Optional[float] = None
    # Leverage
    debt_to_equity:     Optional[float] = None
    net_debt_to_ebitda: Optional[float] = None
    interest_coverage:  Optional[float] = None
    debt_to_assets:     Optional[float] = None
    # Liquidity
    current_ratio:      Optional[float] = None
    quick_ratio:        Optional[float] = None
    # Cash quality
    fcf_conversion:     Optional[float] = None     # FCF / PAT
    cfo_to_pat:         Optional[float] = None
    capex_intensity:    Optional[float] = None     # Capex / Revenue
    # Valuation (populated by comparable_comps.py)
    ev_ebitda:          Optional[float] = None
    pe_ratio:           Optional[float] = None
    pb_ratio:           Optional[float] = None
    ev_sales:           Optional[float] = None
    fcf_yield_pct:      Optional[float] = None
    dividend_yield_pct: Optional[float] = None
    peg_ratio:          Optional[float] = None


class RatioCalculator:

    def calculate(self, nf: NormalisedFinancials,
                   revenue_prev: Optional[float] = None,
                   current_assets: Optional[float] = None,
                   current_liabilities: Optional[float] = None,
                   receivables: Optional[float] = None,
                   inventory: Optional[float] = None,
                   payables: Optional[float] = None,
                   cogs: Optional[float] = None,
                   interest_expense: Optional[float] = None,
                   market_cap: Optional[float] = None,
                   shares_out: Optional[float] = None,
                   net_debt: Optional[float] = None) -> FinancialRatios:

        r = FinancialRatios(period=nf.period)
        rev = nf.revenue or 0
        eq  = nf.equity  or 0
        ic  = nf.invested_capital or 0
        pat = nf.pat     or 0
        ebitda = nf.ebitda or 0
        ebit   = nf.ebit   or 0
        assets = nf.total_assets or 0

        # Margins
        r.gross_margin_pct  = nf.gross_margin_pct
        r.ebitda_margin_pct = nf.ebitda_margin_pct
        r.ebit_margin_pct   = (ebit  / rev * 100) if rev else None
        r.pat_margin_pct    = nf.pat_margin_pct
        r.roe_pct           = nf.roe_pct
        r.roic_pct          = nf.roic_pct
        r.roa_pct           = (pat / assets * 100) if assets else None
        if eq and ic:
            r.roce_pct = (ebit * 0.75 / ic * 100) if ic else None

        # Efficiency
        r.asset_turnover  = (rev / assets) if assets else None
        if rev and receivables:
            r.receivables_days = receivables / rev * 365
        if cogs and inventory:
            r.inventory_days = inventory / cogs * 365
        if cogs and payables:
            r.payables_days = payables / cogs * 365
        if all(x is not None for x in [r.receivables_days, r.inventory_days, r.payables_days]):
            r.cash_conversion_cycle = (r.receivables_days +
                                        r.inventory_days - r.payables_days)

        # Leverage
        nd = net_debt or nf.net_debt or 0
        r.debt_to_equity    = (nd / eq)        if eq else None
        r.net_debt_to_ebitda= (nd / ebitda)    if ebitda else None
        r.interest_coverage = (ebit / interest_expense) if interest_expense and interest_expense > 0 else None
        r.debt_to_assets    = (nd / assets)    if assets else None

        # Liquidity
        if current_assets and current_liabilities and current_liabilities > 0:
            r.current_ratio = current_assets / current_liabilities

        # Cash quality
        r.fcf_conversion = nf.fcf_conversion
        oper_cf = nf.operating_cashflow
        r.cfo_to_pat    = (oper_cf / pat)    if oper_cf and pat else None
        r.capex_intensity = (abs(nf.capex or 0) / rev) if rev and nf.capex else None

        # Valuation
        if market_cap and ebitda:
            ev = market_cap + nd
            r.ev_ebitda = ev / ebitda if ebitda else None
            r.ev_sales  = ev / rev    if rev else None
        if market_cap and pat and shares_out:
            eps = pat / shares_out
            r.pe_ratio = (market_cap / shares_out) / eps if eps else None
        if nf.fcf and market_cap:
            r.fcf_yield_pct = nf.fcf / market_cap * 100

        return r

    def build_time_series(self, financials: list, **kwargs) -> pd.DataFrame:
        """Calculate ratios for each period and return DataFrame."""
        rows = []
        for nf in financials:
            r = self.calculate(nf, **kwargs)
            rows.append({f: getattr(r, f) for f in r.__dataclass_fields__})
        return pd.DataFrame(rows)
