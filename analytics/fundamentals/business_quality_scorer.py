"""
analytics/fundamentals/business_quality_scorer.py
Business Quality Score (BQS) for a single company.
Same methodology as mf-etf-research PBQS but for one company over time.
Scores: ROIC spread, FCF generation, gross margin durability, asset-lightness, TAM growth.
"""
from __future__ import annotations
import datetime as dt
from dataclasses import dataclass, field
from typing import Optional, List
import pandas as pd
import numpy as np
from utils.logger import get_logger, timed

log = get_logger(__name__)

BQS_WEIGHTS = {"roic": 0.35, "fcf": 0.25, "margin": 0.20, "asset_light": 0.10, "growth": 0.10}


@dataclass
class BQSResult:
    ticker: str
    as_of_period: str
    bqs: float                   # 0–100
    roic_score: float
    fcf_score: float
    margin_score: float
    asset_light_score: float
    growth_score: float
    # Raw inputs
    roic_pct: Optional[float] = None
    wacc_pct: float = 11.0
    roic_spread: Optional[float] = None    # ROIC - WACC
    fcf_conversion: Optional[float] = None
    gross_margin_pct: Optional[float] = None
    gross_margin_trend: str = "stable"     # expanding | stable | contracting
    asset_intensity: Optional[float] = None  # Gross FA / Revenue
    revenue_cagr_3y: Optional[float] = None
    tam_growth: Optional[float] = None
    flags: List[str] = field(default_factory=list)
    # Time series
    bqs_history: List[float] = field(default_factory=list)


class BusinessQualityScorer:

    def score(self, financials_df: pd.DataFrame,
               ticker: str,
               wacc_pct: float = 11.0,
               sector: str = "",
               tam_growth: Optional[float] = None) -> BQSResult:
        """
        Score business quality from normalised financials time series.
        financials_df: output of FinancialNormalizer.build_time_series()
        """
        if financials_df.empty:
            return BQSResult(ticker=ticker, as_of_period="N/A", bqs=0.0,
                             roic_score=0, fcf_score=0, margin_score=0,
                             asset_light_score=50, growth_score=0,
                             flags=["NO_DATA"])

        df = financials_df.copy()
        latest = df.iloc[-1] if not df.empty else {}

        roic = self._safe(latest, "roic_pct")
        fcf_conv = self._safe(latest, "fcf_conversion")
        gm = self._safe(latest, "ebitda_margin_pct") or self._safe(latest, "gross_margin_pct")
        rev_growth = self._revenue_cagr(df)

        # Margin trend
        if "ebitda_margin_pct" in df.columns and len(df) >= 3:
            margins = df["ebitda_margin_pct"].dropna().values
            trend_slope = np.polyfit(range(len(margins)), margins, 1)[0]
            margin_trend = "expanding" if trend_slope > 0.5 else ("contracting" if trend_slope < -0.5 else "stable")
        else:
            margin_trend = "stable"

        roic_s  = self._score_roic(roic, wacc_pct)
        fcf_s   = self._score_fcf(fcf_conv)
        margin_s= self._score_margin(gm, margin_trend, sector)
        al_s    = 50.0   # default; override with asset data if available
        growth_s= self._score_growth(rev_growth, tam_growth or 12.0)

        bqs = (roic_s  * BQS_WEIGHTS["roic"] +
               fcf_s   * BQS_WEIGHTS["fcf"] +
               margin_s* BQS_WEIGHTS["margin"] +
               al_s    * BQS_WEIGHTS["asset_light"] +
               growth_s* BQS_WEIGHTS["growth"])

        flags = []
        if roic is not None and roic < wacc_pct:
            flags.append("VALUE_DESTROYING")
        if fcf_conv is not None and fcf_conv < 0.7:
            flags.append("WEAK_FCF_CONVERSION")
        if margin_trend == "contracting":
            flags.append("MARGIN_PRESSURE")

        # Build history
        history = []
        for i, row in df.iterrows():
            r_i = self._safe(row, "roic_pct")
            f_i = self._safe(row, "fcf_conversion")
            g_i = self._safe(row, "ebitda_margin_pct")
            if any(x is not None for x in [r_i, f_i, g_i]):
                h_bqs = (self._score_roic(r_i, wacc_pct) * 0.5 +
                          self._score_fcf(f_i)            * 0.3 +
                          self._score_margin(g_i, "stable", sector) * 0.2)
                history.append(round(h_bqs, 1))

        return BQSResult(
            ticker=ticker,
            as_of_period=str(latest.get("period", "")),
            bqs=round(bqs, 1),
            roic_score=roic_s, fcf_score=fcf_s, margin_score=margin_s,
            asset_light_score=al_s, growth_score=growth_s,
            roic_pct=roic, wacc_pct=wacc_pct,
            roic_spread=round(roic - wacc_pct, 2) if roic else None,
            fcf_conversion=fcf_conv, gross_margin_pct=gm,
            gross_margin_trend=margin_trend,
            revenue_cagr_3y=rev_growth, tam_growth=tam_growth,
            flags=flags, bqs_history=history,
        )

    def _safe(self, row, key: str) -> Optional[float]:
        v = row.get(key) if isinstance(row, dict) else (
            row[key] if key in row.index else None)
        try: return float(v) if v is not None else None
        except: return None

    def _revenue_cagr(self, df: pd.DataFrame) -> Optional[float]:
        if "revenue" not in df.columns or len(df) < 3: return None
        revs = df["revenue"].dropna().values
        if revs[0] <= 0: return None
        years = min(len(revs)-1, 3)
        return ((revs[-1]/revs[-1-years])**(1/years)-1)*100

    def _score_roic(self, roic: Optional[float], wacc: float) -> float:
        if roic is None: return 40.0
        spread = roic - wacc
        if spread >= 20:  return 95.0
        elif spread >= 12: return 82.0
        elif spread >= 6:  return 70.0
        elif spread >= 2:  return 58.0
        elif spread >= 0:  return 45.0
        else:              return max(5, 35 + spread * 2)

    def _score_fcf(self, fcf_conv: Optional[float]) -> float:
        if fcf_conv is None: return 50.0
        if fcf_conv >= 1.2:  return 92.0
        elif fcf_conv >= 1.0: return 80.0
        elif fcf_conv >= 0.8: return 65.0
        elif fcf_conv >= 0.6: return 45.0
        else:                 return max(5, fcf_conv * 50)

    def _score_margin(self, margin: Optional[float], trend: str, sector: str) -> float:
        if margin is None: return 50.0
        # Sector-adjusted margin benchmarks
        targets = {"IT": 25, "PHARMA": 20, "FMCG": 18, "BANKING": 0,
                    "METALS": 15, "CEMENT": 18, "ENERGY": 12}
        target = targets.get(sector.upper(), 18)
        if margin >= target * 1.5:  score = 88.0
        elif margin >= target:       score = 72.0
        elif margin >= target * 0.7: score = 55.0
        else:                        score = 35.0
        if trend == "expanding":   score = min(100, score + 8)
        elif trend == "contracting": score = max(0, score - 12)
        return score

    def _score_growth(self, cagr: Optional[float], tam_growth: float) -> float:
        if cagr is None: return 50.0
        rel = cagr - tam_growth
        if cagr >= 25 and rel >= 8:  return 92.0
        elif cagr >= 15 and rel >= 3: return 75.0
        elif cagr >= 8:               return 58.0
        elif cagr >= 0:               return 40.0
        else:                         return max(0, 30 + cagr)
