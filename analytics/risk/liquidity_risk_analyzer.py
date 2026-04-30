"""analytics/risk/liquidity_risk_analyzer.py — Stock liquidity: float, bid-ask, days-to-liquidate."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional
import pandas as pd
import numpy as np
from utils.logger import get_logger

log = get_logger(__name__)


@dataclass
class LiquidityRiskResult:
    ticker: str
    avg_daily_volume_cr: float
    market_cap_cr: float
    float_pct: float
    days_to_liquidate_1pct_float: float
    impact_cost_pct: float          # Market impact of large trade
    liquidity_score: float          # 0–100 (higher = more liquid)
    verdict: str
    narrative: str = ""


class LiquidityRiskAnalyzer:

    def analyse(self, ticker: str,
                 price_df: pd.DataFrame,
                 market_cap_cr: float,
                 float_pct: float = 40.0,
                 position_size_cr: float = 10.0) -> LiquidityRiskResult:

        if price_df.empty or "volume" not in price_df.columns:
            return LiquidityRiskResult(ticker=ticker, avg_daily_volume_cr=0,
                market_cap_cr=market_cap_cr, float_pct=float_pct,
                days_to_liquidate_1pct_float=999, impact_cost_pct=5.0,
                liquidity_score=20.0, verdict="ILLIQUID", narrative="No price data.")

        closes  = price_df["close"].values[-60:]   # 60-day window
        volumes = price_df["volume"].values[-60:]
        avg_vol = np.mean(volumes)
        avg_price = np.mean(closes)
        avg_daily_value_cr = avg_vol * avg_price / 1e7   # INR Cr

        # Float size
        float_cr = market_cap_cr * float_pct / 100
        one_pct_float_cr = float_cr * 0.01

        # Days to liquidate 1% of float
        dtl = one_pct_float_cr / avg_daily_value_cr if avg_daily_value_cr > 0 else 999

        # Market impact (simplified Kyle's lambda)
        impact_pct = max(0.05, position_size_cr / avg_daily_value_cr * 2)

        # Score
        score = 80.0
        if avg_daily_value_cr < 5:    score -= 40
        elif avg_daily_value_cr < 20: score -= 20
        elif avg_daily_value_cr < 50: score -= 10
        if dtl > 10: score -= 20
        if dtl > 30: score -= 20
        score = max(0, min(100, score))

        verdict = ("LIQUID" if score >= 70 else "MODERATE" if score >= 40 else "ILLIQUID")

        return LiquidityRiskResult(
            ticker=ticker, avg_daily_volume_cr=round(avg_daily_value_cr, 2),
            market_cap_cr=market_cap_cr, float_pct=float_pct,
            days_to_liquidate_1pct_float=round(dtl, 1),
            impact_cost_pct=round(impact_cost_pct, 2),
            liquidity_score=round(score, 1), verdict=verdict,
            narrative=(f"Avg daily turnover ₹{avg_daily_value_cr:.0f}Cr. "
                       f"Impact cost for ₹{position_size_cr:.0f}Cr position: {impact_cost_pct:.2f}%. "
                       f"Liquidity: {verdict}.")
        )
