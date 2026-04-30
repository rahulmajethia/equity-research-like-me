"""analytics/fundamentals/capital_structure_analyzer.py — WACC, debt maturity, interest coverage, leverage."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, List
import pandas as pd
from utils.logger import get_logger

log = get_logger(__name__)


@dataclass
class CapitalStructureResult:
    ticker: str
    wacc_pct: float
    cost_of_equity_pct: float
    cost_of_debt_pct: float
    debt_to_equity: Optional[float] = None
    net_debt_to_ebitda: Optional[float] = None
    interest_coverage: Optional[float] = None
    debt_to_assets: Optional[float] = None
    equity_pct: float = 100.0
    debt_pct: float = 0.0
    financial_strength_score: float = 50.0
    flags: List[str] = field(default_factory=list)
    narrative: str = ""


class CapitalStructureAnalyzer:

    def analyse(self, ticker: str,
                 financials_df: Optional[pd.DataFrame] = None,
                 beta: float = 1.0,
                 risk_free_rate_pct: float = 7.1,
                 equity_risk_premium_pct: float = 5.5,
                 tax_rate_pct: float = 25.0,
                 market_cap_cr: Optional[float] = None) -> CapitalStructureResult:

        # CAPM cost of equity
        ke = risk_free_rate_pct + beta * equity_risk_premium_pct

        # Derive from financials
        nd = ebitda = ebit = eq = assets = None
        if financials_df is not None and not financials_df.empty:
            lat = financials_df.iloc[-1]
            def g(c): return float(lat[c]) if c in lat.index and pd.notna(lat[c]) else None
            nd = g("net_debt"); ebitda = g("ebitda"); ebit = g("ebit"); eq = g("equity"); assets = g("total_assets")

        # Estimate cost of debt
        kd_pre = 9.0   # India avg corporate debt rate
        kd = kd_pre * (1 - tax_rate_pct/100)

        # Capital weights
        nd_val = nd or 0
        eq_val = market_cap_cr or eq or 1
        total  = abs(nd_val) + eq_val
        w_e = eq_val / total if total else 1.0
        w_d = abs(nd_val) / total if total else 0.0

        wacc = w_e * ke + w_d * kd

        de   = (nd_val / eq_val)   if eq_val and nd_val else None
        nd_e = (nd_val / ebitda)   if ebitda and nd_val else None
        ic   = (ebit / (nd_val * kd_pre/100)) if nd_val and nd_val > 0 and ebit else None

        # Financial strength score
        score = 70.0
        flags = []
        if de is not None:
            if de > 3:   score -= 25; flags.append("HIGH_LEVERAGE")
            elif de > 1: score -= 10
            elif de < 0: score += 10   # Net cash
        if nd_e is not None:
            if nd_e > 4:  score -= 15; flags.append("DEBT_EBITDA_STRESS")
            elif nd_e > 2.5: score -= 8
            elif nd_e < 0:  score += 10
        if ic is not None:
            if ic < 2:  score -= 15; flags.append("THIN_INTEREST_COVER")
            elif ic >= 5: score += 8

        return CapitalStructureResult(
            ticker=ticker, wacc_pct=round(wacc, 2),
            cost_of_equity_pct=round(ke, 2), cost_of_debt_pct=round(kd, 2),
            debt_to_equity=round(de, 2) if de else None,
            net_debt_to_ebitda=round(nd_e, 2) if nd_e else None,
            interest_coverage=round(ic, 2) if ic else None,
            equity_pct=round(w_e*100, 1), debt_pct=round(w_d*100, 1),
            financial_strength_score=round(min(100, max(0, score)), 1),
            flags=flags, narrative=self._narrative(score, flags, de, nd_e),
        )

    def _narrative(self, score, flags, de, nd_e) -> str:
        if score >= 75: return "Strong balance sheet. Low leverage, ample coverage."
        if score >= 50: return f"Moderate leverage. {'Monitor: ' + ', '.join(flags) if flags else 'Manageable.'}"
        return f"Balance sheet risk. {', '.join(flags)}."
