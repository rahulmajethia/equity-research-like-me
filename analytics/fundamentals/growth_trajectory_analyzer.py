"""analytics/fundamentals/growth_trajectory_analyzer.py — GTS: forward EPS, PEG, estimate revisions, TAM."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, List
import pandas as pd
from utils.logger import get_logger

log = get_logger(__name__)


@dataclass
class GTSResult:
    ticker: str
    gts: float                      # 0–100
    trajectory_score: float
    estimate_momentum_score: float
    valuation_growth_score: float
    revenue_cagr_3y: Optional[float] = None
    fwd_eps_growth_pct: Optional[float] = None
    estimate_revision_30d_pct: Optional[float] = None
    peg_ratio: Optional[float] = None
    tam_growth_pct: Optional[float] = None
    order_book_to_revenue: Optional[float] = None
    flags: List[str] = field(default_factory=list)
    narrative: str = ""


GTS_W = {"trajectory": 0.35, "estimate": 0.40, "valuation": 0.25}


class GrowthTrajectoryAnalyzer:

    def score(self, ticker: str,
               financials_df: Optional[pd.DataFrame] = None,
               fwd_eps_growth_pct: Optional[float] = None,
               estimate_revision_30d_pct: Optional[float] = None,
               estimate_revision_90d_pct: Optional[float] = None,
               estimate_dispersion_pct: Optional[float] = None,
               peg_ratio: Optional[float] = None,
               forward_pe: Optional[float] = None,
               tam_growth_pct: Optional[float] = None,
               order_book_to_revenue: Optional[float] = None,
               earnings_surprises: Optional[List[float]] = None) -> GTSResult:

        rev_cagr = None
        if financials_df is not None and not financials_df.empty and "revenue" in financials_df.columns:
            revs = financials_df["revenue"].dropna().values
            if len(revs) >= 3 and revs[0] > 0:
                rev_cagr = ((revs[-1]/revs[-min(4,len(revs))])**(1/3)-1)*100

        traj = self._trajectory(rev_cagr, tam_growth_pct or 12.0)
        est  = self._estimate(fwd_eps_growth_pct, estimate_revision_30d_pct,
                               estimate_revision_90d_pct, estimate_dispersion_pct, earnings_surprises)
        val  = self._valuation(peg_ratio, forward_pe, fwd_eps_growth_pct)

        gts = traj*GTS_W["trajectory"] + est*GTS_W["estimate"] + val*GTS_W["valuation"]
        flags = []
        if estimate_revision_30d_pct is not None and estimate_revision_30d_pct < -5:
            flags.append("ESTIMATE_CUTS")
        if peg_ratio and peg_ratio > 3:
            flags.append("EXPENSIVE_GROWTH")
        if order_book_to_revenue and order_book_to_revenue >= 2.5:
            flags.append("STRONG_ORDER_BOOK")

        return GTSResult(
            ticker=ticker, gts=round(gts, 1),
            trajectory_score=traj, estimate_momentum_score=est, valuation_growth_score=val,
            revenue_cagr_3y=rev_cagr, fwd_eps_growth_pct=fwd_eps_growth_pct,
            estimate_revision_30d_pct=estimate_revision_30d_pct,
            peg_ratio=peg_ratio, tam_growth_pct=tam_growth_pct,
            order_book_to_revenue=order_book_to_revenue,
            flags=flags, narrative=self._narrative(gts, flags),
        )

    def _trajectory(self, cagr: Optional[float], tam: float) -> float:
        if cagr is None: return 50.0
        rel = cagr - tam
        base = (90 if cagr >= 30 else 75 if cagr >= 20 else 60 if cagr >= 12 else 40 if cagr >= 5 else 20)
        return min(100, max(0, base + (8 if rel > 8 else -10 if rel < -5 else 0)))

    def _estimate(self, fwd: Optional[float], rev30: Optional[float],
                   rev90: Optional[float], dispersion: Optional[float],
                   surprises: Optional[List[float]]) -> float:
        score = 50.0
        if fwd:
            score = (85 if fwd >= 25 else 72 if fwd >= 15 else 58 if fwd >= 8 else 40 if fwd >= 0 else max(0, 30 + fwd))
        if rev30:
            if rev30 > 5:    score = min(100, score + 15)
            elif rev30 > 2:  score = min(100, score + 8)
            elif rev30 < -5: score = max(0, score - 15)
            elif rev30 < -2: score = max(0, score - 8)
        if rev90:
            if rev90 > 8:    score = min(100, score + 8)
            elif rev90 < -8: score = max(0, score - 8)
        if dispersion and dispersion < 5:   score = min(100, score + 5)
        if surprises:
            import numpy as np
            avg_s = np.mean(surprises)
            pct_b = np.mean([x > 0 for x in surprises])
            if avg_s > 5 and pct_b >= 0.75: score = min(100, score + 8)
            elif avg_s < -3: score = max(0, score - 8)
        return round(score, 1)

    def _valuation(self, peg: Optional[float], fpe: Optional[float], fwd: Optional[float]) -> float:
        if peg:
            return (95 if peg <= 0.5 else 80 if peg <= 1.0 else 65 if peg <= 1.5 else
                    50 if peg <= 2.0 else 35 if peg <= 2.5 else max(0, 15 - (peg-2.5)*5))
        if fpe and fwd and fwd > 0:
            implied = fpe / fwd
            return self._valuation(implied, None, None)
        return 50.0

    def _narrative(self, gts: float, flags: List[str]) -> str:
        if gts >= 75: return f"Strong forward momentum. {'Estimate cuts are a risk.' if 'ESTIMATE_CUTS' in flags else 'Analysts upgrading.'}"
        if gts >= 55: return "Moderate growth visibility. Monitor estimate revisions."
        return f"Growth concerns. {', '.join(flags) if flags else 'Weak forward EPS trajectory.'}"
