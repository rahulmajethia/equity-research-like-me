"""nlp/broker_note_aggregator.py — Broker note NLP: consensus, conviction, revision signals."""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from typing import List, Optional
import numpy as np
from utils.logger import get_logger

log = get_logger(__name__)

@dataclass
class BrokerNote:
    broker: str; date: str
    recommendation: str; price_target: float
    upside_pct: float; conviction: str
    key_thesis: str = ""; key_risk: str = ""

@dataclass
class BrokerConsensus:
    ticker: str
    buy_count: int; hold_count: int; sell_count: int
    consensus_pt: float; pt_dispersion_pct: float
    consensus_rec: str; sentiment_trend: str   # upgrading | stable | downgrading
    avg_upside_pct: float
    notes: List[BrokerNote] = field(default_factory=list)
    narrative: str = ""

class BrokerNoteAggregator:

    def aggregate(self, ticker: str, current_price: float,
                   raw_notes: List[dict]) -> BrokerConsensus:
        if not raw_notes:
            return BrokerConsensus(ticker=ticker, buy_count=0, hold_count=0, sell_count=0,
                consensus_pt=current_price, pt_dispersion_pct=0,
                consensus_rec="HOLD", sentiment_trend="stable", avg_upside_pct=0,
                narrative="No broker data.")

        notes = []
        pts = []
        buys = holds = sells = 0
        for n in raw_notes:
            rec  = n.get("recommendation","HOLD").upper()
            pt   = float(n.get("price_target", current_price))
            up   = (pt - current_price) / current_price * 100 if current_price else 0
            conv = ("high" if n.get("conviction","") in ("HIGH","OW","Strong Buy") else "moderate")
            notes.append(BrokerNote(
                broker=n.get("broker",""), date=n.get("date",""),
                recommendation=rec, price_target=pt, upside_pct=round(up,1),
                conviction=conv, key_thesis=n.get("thesis",""), key_risk=n.get("risk","")))
            pts.append(pt)
            if rec in ("BUY","OW","ADD","STRONG BUY","OUTPERFORM"): buys += 1
            elif rec in ("SELL","UW","REDUCE","UNDERPERFORM"):       sells += 1
            else: holds += 1

        consensus_pt = float(np.mean(pts))
        dispersion   = float(np.std(pts) / consensus_pt * 100) if consensus_pt else 0
        avg_upside   = (consensus_pt - current_price) / current_price * 100
        consensus_rec = ("BUY" if buys > holds + sells else "SELL" if sells > buys + holds else "HOLD")

        # Trend: compare recent 3 vs older recs (simplified)
        recent_pts = pts[:3]; older_pts = pts[3:]
        trend = ("upgrading" if (np.mean(recent_pts) > np.mean(older_pts) * 1.03 if older_pts else False)
                 else "downgrading" if (np.mean(recent_pts) < np.mean(older_pts) * 0.97 if older_pts else False)
                 else "stable")

        return BrokerConsensus(
            ticker=ticker, buy_count=buys, hold_count=holds, sell_count=sells,
            consensus_pt=round(consensus_pt,2), pt_dispersion_pct=round(dispersion,1),
            consensus_rec=consensus_rec, sentiment_trend=trend,
            avg_upside_pct=round(avg_upside,1), notes=notes,
            narrative=(f"Consensus: {consensus_rec} | PT ₹{consensus_pt:.0f} ({avg_upside:+.1f}% upside). "
                       f"B/H/S: {buys}/{holds}/{sells}. PT dispersion: {dispersion:.1f}%. Trend: {trend}."))
