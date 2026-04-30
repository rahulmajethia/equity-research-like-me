"""analytics/fundamentals/management_quality_scorer.py — MQI: ROCE trend, buybacks, governance."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, List
import numpy as np
import pandas as pd
from utils.logger import get_logger

log = get_logger(__name__)


@dataclass
class MQIResult:
    ticker: str
    mqi: float                  # 0–100
    roce_score: float
    capital_allocation_score: float
    governance_score: float
    roce_history: Optional[List[float]] = None
    promoter_pledge_pct: Optional[float] = None
    buyback_value_cr: Optional[float] = None
    dividend_growth_3y: Optional[float] = None
    guidance_accuracy: Optional[float] = None
    flags: List[str] = field(default_factory=list)
    narrative: str = ""


MQI_W = {"roce": 0.35, "capital": 0.35, "governance": 0.30}


class ManagementQualityScorer:

    def score(self, ticker: str,
               financials_df: Optional[pd.DataFrame] = None,
               promoter_pledge_pct: float = 0.0,
               promoter_buying: bool = False,
               pledge_trend: str = "stable",
               buyback_value_cr: Optional[float] = None,
               dividend_growth_3y: Optional[float] = None,
               guidance_accuracy_pct: Optional[float] = None,
               rpt_to_revenue_pct: float = 0.0) -> MQIResult:

        roce_hist = None
        if financials_df is not None and not financials_df.empty and "roic_pct" in financials_df.columns:
            roce_hist = financials_df["roic_pct"].dropna().tolist()

        roce_s = self._roce(roce_hist)
        cap_s  = self._capital(buyback_value_cr, dividend_growth_3y)
        gov_s  = self._governance(promoter_pledge_pct, promoter_buying, pledge_trend,
                                    guidance_accuracy_pct, rpt_to_revenue_pct)

        mqi = roce_s*MQI_W["roce"] + cap_s*MQI_W["capital"] + gov_s*MQI_W["governance"]
        flags = []
        if promoter_pledge_pct > 20: flags.append("HIGH_PROMOTER_PLEDGE")
        if roce_hist and len(roce_hist) >= 2 and roce_hist[-1] < roce_hist[0] - 5:
            flags.append("ROCE_DECLINING")

        return MQIResult(
            ticker=ticker, mqi=round(mqi, 1),
            roce_score=roce_s, capital_allocation_score=cap_s, governance_score=gov_s,
            roce_history=roce_hist, promoter_pledge_pct=promoter_pledge_pct,
            buyback_value_cr=buyback_value_cr, dividend_growth_3y=dividend_growth_3y,
            guidance_accuracy=guidance_accuracy_pct, flags=flags,
            narrative=self._narrative(mqi, flags),
        )

    def _roce(self, hist: Optional[List[float]]) -> float:
        if not hist: return 50.0
        avg = np.mean(hist)
        trend = np.polyfit(range(len(hist)), hist, 1)[0] if len(hist) >= 2 else 0
        base = (90 if avg >= 30 else 75 if avg >= 20 else 55 if avg >= 12 else 35 if avg >= 8 else 15)
        return min(100, max(0, base + (8 if trend > 2 else -12 if trend < -2 else 0)))

    def _capital(self, buyback: Optional[float], div_growth: Optional[float]) -> float:
        score = 55.0
        if buyback and buyback > 0: score += 10
        if div_growth:
            if div_growth > 15: score += 10
            elif div_growth > 5: score += 5
            elif div_growth < 0: score -= 8
        return min(100, max(0, score))

    def _governance(self, pledge: float, buying: bool, trend: str,
                     accuracy: Optional[float], rpt: float) -> float:
        score = 60.0
        if pledge == 0:   score += 10
        elif pledge < 5:  score += 5
        elif pledge > 30: score -= 20
        elif pledge > 10: score -= 10
        if buying:                    score += 12
        if trend == "reducing":       score += 8
        elif trend == "increasing":   score -= 12
        if accuracy: score += (accuracy - 60) * 0.3
        if rpt > 15: score -= 12
        elif rpt > 7: score -= 6
        return min(100, max(0, score))

    def _narrative(self, mqi: float, flags: List[str]) -> str:
        if mqi >= 75: return "Strong management quality. Disciplined capital allocators."
        if mqi >= 55: return f"Average management quality. {'; '.join(flags) if flags else 'Monitor governance.'}"
        return f"Management quality concerns: {', '.join(flags)}."
