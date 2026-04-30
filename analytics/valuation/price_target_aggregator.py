"""analytics/valuation/price_target_aggregator.py — Broker PT consensus, dispersion, drift alerts."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional
import numpy as np
from utils.logger import get_logger

log = get_logger(__name__)

@dataclass
class BrokerPT:
    broker: str
    price_target: float
    recommendation: str   # BUY | ADD | HOLD | REDUCE | SELL
    date_updated: str = ""

@dataclass
class PriceTargetResult:
    ticker: str
    current_price: float
    consensus_pt: float
    upside_to_consensus_pct: float
    buy_count: int
    hold_count: int
    sell_count: int
    pt_high: float
    pt_low: float
    pt_dispersion_pct: float   # std/mean
    conviction: str            # high | moderate | low
    brokers: List[BrokerPT] = field(default_factory=list)
    narrative: str = ""

class PriceTargetAggregator:
    def aggregate(self, ticker: str, current_price: float,
                   brokers: List[dict]) -> PriceTargetResult:
        if not brokers:
            return PriceTargetResult(ticker=ticker, current_price=current_price,
                consensus_pt=current_price, upside_to_consensus_pct=0,
                buy_count=0, hold_count=0, sell_count=0,
                pt_high=current_price, pt_low=current_price, pt_dispersion_pct=0,
                conviction="low", narrative="No broker data.")

        pts  = [b["price_target"] for b in brokers]
        recs = [b.get("recommendation","HOLD") for b in brokers]
        consensus = float(np.mean(pts))
        upside = (consensus - current_price) / current_price * 100
        dispersion = float(np.std(pts) / consensus * 100) if consensus else 0
        buys  = sum(1 for r in recs if r in ("BUY","ADD","OUTPERFORM","OW"))
        holds = sum(1 for r in recs if r in ("HOLD","NEUTRAL","EW","MP"))
        sells = sum(1 for r in recs if r in ("SELL","REDUCE","UNDERPERFORM","UW"))
        conviction = ("high" if dispersion < 10 and buys > holds + sells
                       else "low" if dispersion > 25 else "moderate")
        br = [BrokerPT(b["broker"], b["price_target"], b.get("recommendation","HOLD")) for b in brokers]
        return PriceTargetResult(
            ticker=ticker, current_price=current_price,
            consensus_pt=round(consensus,2), upside_to_consensus_pct=round(upside,1),
            buy_count=buys, hold_count=holds, sell_count=sells,
            pt_high=max(pts), pt_low=min(pts), pt_dispersion_pct=round(dispersion,1),
            conviction=conviction, brokers=br,
            narrative=(f"Consensus PT: ₹{consensus:.0f} ({upside:+.1f}% upside). "
                       f"B/H/S: {buys}/{holds}/{sells}. Dispersion: {dispersion:.0f}%. Conviction: {conviction}."))
