"""
analytics/technicals/technical_analyzer.py
Technical analysis for entry/exit timing ONLY.
Thesis is NEVER determined by technicals — only the entry price point.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, List
import pandas as pd
import numpy as np
from utils.logger import get_logger

log = get_logger(__name__)


@dataclass
class TechnicalResult:
    ticker: str
    rsi_14: Optional[float] = None
    rsi_signal: str = "neutral"       # oversold | neutral | overbought
    macd: Optional[float] = None
    macd_signal: Optional[float] = None
    macd_crossover: str = "neutral"   # bullish | neutral | bearish
    ma_50: Optional[float] = None
    ma_200: Optional[float] = None
    price_vs_ma50_pct: Optional[float] = None
    price_vs_ma200_pct: Optional[float] = None
    golden_cross: bool = False
    death_cross: bool = False
    support: Optional[float] = None
    resistance: Optional[float] = None
    volume_trend: str = "neutral"     # accumulation | neutral | distribution
    entry_signal: str = "neutral"     # good_entry | neutral | extended
    narrative: str = ""


class TechnicalAnalyzer:

    def analyse(self, ticker: str, prices: pd.DataFrame) -> TechnicalResult:
        if prices.empty or len(prices) < 50:
            return TechnicalResult(ticker=ticker, narrative="Insufficient price history.")

        closes = prices.sort_values("date")["close"].values
        volumes = prices["volume"].values if "volume" in prices.columns else None

        rsi   = self._rsi(closes)
        macd, macd_sig = self._macd(closes)
        ma50  = float(np.mean(closes[-50:]))
        ma200 = float(np.mean(closes[-200:])) if len(closes) >= 200 else None
        price = closes[-1]

        rsi_signal = ("oversold" if rsi < 35 else "overbought" if rsi > 70 else "neutral")
        macd_cross = ("bullish" if macd and macd_sig and macd > macd_sig else
                       "bearish" if macd and macd_sig and macd < macd_sig else "neutral")

        golden = death = False
        if ma200:
            ma50_prev  = float(np.mean(closes[-51:-1]))
            ma200_prev = float(np.mean(closes[-201:-1])) if len(closes) >= 201 else None
            if ma200_prev:
                golden = ma50 > ma200 and ma50_prev <= ma200_prev
                death  = ma50 < ma200 and ma50_prev >= ma200_prev

        # Support/Resistance (52-week)
        period = closes[-252:] if len(closes) >= 252 else closes
        support    = float(np.percentile(period, 10))
        resistance = float(np.percentile(period, 90))

        p_vs_50  = (price / ma50 - 1) * 100
        p_vs_200 = (price / ma200 - 1) * 100 if ma200 else None

        # Volume trend
        vol_trend = "neutral"
        if volumes is not None and len(volumes) >= 20:
            recent_vol = np.mean(volumes[-5:])
            avg_vol    = np.mean(volumes[-20:])
            if recent_vol > avg_vol * 1.3:  vol_trend = "accumulation"
            elif recent_vol < avg_vol * 0.7: vol_trend = "distribution"

        # Entry signal (timing only — not thesis!)
        entry = "neutral"
        bullish_signals = sum([rsi_signal == "oversold", macd_cross == "bullish",
                                golden, price < ma50 * 1.02])
        if bullish_signals >= 3:  entry = "good_entry"
        elif rsi_signal == "overbought" and p_vs_50 and p_vs_50 > 15: entry = "extended"

        return TechnicalResult(
            ticker=ticker, rsi_14=round(rsi,1), rsi_signal=rsi_signal,
            macd=round(macd,2) if macd else None,
            macd_signal=round(macd_sig,2) if macd_sig else None,
            macd_crossover=macd_cross, ma_50=round(ma50,2),
            ma_200=round(ma200,2) if ma200 else None,
            price_vs_ma50_pct=round(p_vs_50,1),
            price_vs_ma200_pct=round(p_vs_200,1) if p_vs_200 else None,
            golden_cross=golden, death_cross=death,
            support=round(support,2), resistance=round(resistance,2),
            volume_trend=vol_trend, entry_signal=entry,
            narrative=(f"RSI {rsi:.0f} ({rsi_signal}). MACD {macd_cross}. "
                       f"Price vs 50MA: {p_vs_50:+.1f}%. Entry: {entry}. "
                       "Note: Technicals used for entry timing only, not thesis.")
        )

    def _rsi(self, closes: np.ndarray, period: int = 14) -> float:
        deltas = np.diff(closes[-period*2:])
        gains  = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        avg_gain = np.mean(gains[-period:])
        avg_loss = np.mean(losses[-period:])
        if avg_loss == 0: return 100.0
        rs = avg_gain / avg_loss
        return 100 - (100 / (1 + rs))

    def _macd(self, closes: np.ndarray):
        if len(closes) < 26: return None, None
        ema12 = self._ema(closes, 12)
        ema26 = self._ema(closes, 26)
        macd  = ema12 - ema26
        signal = self._ema(np.array([macd]*9), 9)  # simplified
        return float(macd), float(signal)

    def _ema(self, data: np.ndarray, period: int) -> float:
        k = 2 / (period + 1)
        ema = data[0]
        for v in data[1:]:
            ema = v * k + ema * (1 - k)
        return ema
