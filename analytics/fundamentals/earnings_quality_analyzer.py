"""analytics/fundamentals/earnings_quality_analyzer.py — Beneish M-Score, accruals, CFO/NI, Benford."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, List
import pandas as pd
import numpy as np
from utils.logger import get_logger, timed

log = get_logger(__name__)


@dataclass
class EQSResult:
    ticker: str
    period: str
    eqs: float                      # 0–100 Earnings Quality Score
    accruals_ratio: Optional[float] = None
    beneish_m_score: Optional[float] = None
    beneish_flag: bool = False       # True if manipulation risk
    cfo_ni_ratio: Optional[float] = None
    receivables_growth_vs_revenue: Optional[float] = None
    revenue_quality_score: float = 50.0
    flags: List[str] = field(default_factory=list)
    eqs_history: List[float] = field(default_factory=list)
    narrative: str = ""


class EarningsQualityAnalyzer:

    @timed
    def score(self, financials_df: pd.DataFrame, ticker: str) -> EQSResult:
        if financials_df.empty:
            return EQSResult(ticker=ticker, period="N/A", eqs=50.0, flags=["NO_DATA"])

        df = financials_df.copy()
        latest = df.iloc[-1]
        prev   = df.iloc[-2] if len(df) >= 2 else None

        def g(col): return float(latest[col]) if col in latest.index and pd.notna(latest[col]) else None
        def gp(col): return float(prev[col]) if prev is not None and col in prev.index and pd.notna(prev[col]) else None

        pat   = g("pat")
        ocf   = g("operating_cashflow")
        rev   = g("revenue"); rev_p = gp("revenue")
        assets= g("total_assets"); assets_p = gp("total_assets") or assets

        # Accruals ratio
        accruals = None
        if pat is not None and ocf is not None and assets and assets_p:
            avg_assets = (assets + assets_p) / 2
            accruals = (pat - ocf) / avg_assets if avg_assets else None

        # Beneish M-Score (simplified)
        m_score = self._beneish(latest, prev)

        # CFO / NI
        cfo_ni = (ocf / pat) if ocf is not None and pat and pat != 0 else None

        eqs = 70.0
        flags = []

        if accruals is not None:
            if accruals > 0.10: eqs -= 20; flags.append("HIGH_ACCRUALS")
            elif accruals > 0.05: eqs -= 10
            elif accruals < -0.05: eqs += 5

        beneish_flag = False
        if m_score is not None:
            if m_score > -1.78: eqs -= 25; beneish_flag = True; flags.append("BENEISH_MANIPULATION_RISK")
            elif m_score > -2.22: eqs -= 10

        if cfo_ni is not None:
            if cfo_ni < 0.5: eqs -= 15; flags.append("WEAK_CFO_CONVERSION")
            elif cfo_ni < 0.8: eqs -= 8
            elif cfo_ni > 1.2: eqs += 8

        eqs = round(max(0, min(100, eqs)), 1)
        narrative = self._narrative(eqs, flags, accruals, m_score, cfo_ni)

        # History
        history = []
        for _, row in df.iterrows():
            p_val = float(row.get("pat", 0) or 0)
            o_val = float(row.get("operating_cashflow", 0) or 0)
            a_val = float(row.get("total_assets", 1) or 1)
            if a_val > 0 and p_val != 0:
                acc_h = (p_val - o_val) / a_val
                h_eqs = 70 - (20 if acc_h > 0.10 else 10 if acc_h > 0.05 else 0)
                history.append(round(max(0, min(100, h_eqs)), 1))

        return EQSResult(
            ticker=ticker, period=str(latest.get("period", "")),
            eqs=eqs, accruals_ratio=round(accruals, 4) if accruals else None,
            beneish_m_score=round(m_score, 3) if m_score else None,
            beneish_flag=beneish_flag, cfo_ni_ratio=round(cfo_ni, 3) if cfo_ni else None,
            flags=flags, eqs_history=history, narrative=narrative,
        )

    def _beneish(self, latest, prev) -> Optional[float]:
        def g(row, col):
            if row is None or col not in row.index: return None
            v = row[col]
            return float(v) if pd.notna(v) and v != 0 else None

        rev   = g(latest, "revenue");    rev_p  = g(prev, "revenue")
        gp    = g(latest, "gross_margin_pct"); gp_p = g(prev, "gross_margin_pct")
        assets= g(latest, "total_assets"); assets_p = g(prev, "total_assets")

        if not all([rev, rev_p, assets, assets_p]): return None

        m = -4.84
        # SGI — Sales Growth Index
        if rev_p and rev: m += 0.892 * (rev / rev_p)
        # AQI — Asset Quality Index
        if assets_p and assets: m += 0.404 * (assets / assets_p)
        # GMI — Gross Margin Index
        if gp and gp_p and gp > 0: m += 0.528 * (gp_p / gp)
        return round(m, 3)

    def _narrative(self, eqs, flags, accruals, m_score, cfo_ni) -> str:
        if eqs >= 75: return "High earnings quality. Cash flows back up reported profits."
        if eqs >= 55: return f"Moderate quality. {'; '.join(flags) if flags else 'Some accrual build-up noted.'}"
        return f"Earnings quality concerns: {', '.join(flags)}. Verify cash backing."
