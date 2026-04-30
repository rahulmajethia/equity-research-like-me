"""analytics/valuation/comparable_comps.py — EV/EBITDA, P/E, P/B vs peers, percentile ranks."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, List, Dict
import pandas as pd
import numpy as np
from utils.logger import get_logger, timed

log = get_logger(__name__)


@dataclass
class CompsResult:
    ticker: str
    sector: str
    ev_ebitda: Optional[float] = None
    pe_forward: Optional[float] = None
    pb_ratio: Optional[float] = None
    ev_sales: Optional[float] = None
    fcf_yield_pct: Optional[float] = None
    # Peer percentiles (0=cheapest, 100=most expensive)
    ev_ebitda_pct: Optional[float] = None
    pe_pct: Optional[float] = None
    pb_pct: Optional[float] = None
    # Peer stats
    peer_median_ev_ebitda: Optional[float] = None
    peer_median_pe: Optional[float] = None
    premium_to_peer_pct: Optional[float] = None   # EV/EBITDA premium
    valuation_score: float = 50.0    # 0–100 (higher = cheaper vs peers)
    verdict: str = "FAIR"
    peer_data: List[Dict] = field(default_factory=list)
    narrative: str = ""


class ComparableComps:

    @timed
    def compare(self, ticker: str, sector: str,
                 subject: Dict,
                 peers: List[Dict]) -> CompsResult:
        """
        subject & peers: dicts with keys:
          ticker, ev_ebitda, pe_forward, pb_ratio, ev_sales, fcf_yield_pct,
          revenue_growth_pct, roic_pct
        """
        all_companies = [subject] + peers

        def pct_rank(val, all_vals, invert=True):
            """Lower multiple = cheaper = higher score when invert=True."""
            vals = [v for v in all_vals if v is not None]
            if not vals or val is None: return None
            rank = sum(1 for v in vals if v < val) / len(vals) * 100
            return round(100 - rank if invert else rank, 1)

        ev_ebs  = [c.get("ev_ebitda")   for c in all_companies]
        pes     = [c.get("pe_forward")  for c in all_companies]
        pbs     = [c.get("pb_ratio")    for c in all_companies]

        subj_ev = subject.get("ev_ebitda")
        subj_pe = subject.get("pe_forward")
        subj_pb = subject.get("pb_ratio")

        peer_ev_vals = [p.get("ev_ebitda") for p in peers if p.get("ev_ebitda")]
        peer_pe_vals = [p.get("pe_forward") for p in peers if p.get("pe_forward")]
        med_ev = float(np.median(peer_ev_vals)) if peer_ev_vals else None
        med_pe = float(np.median(peer_pe_vals)) if peer_pe_vals else None

        premium = ((subj_ev - med_ev) / med_ev * 100
                    if subj_ev and med_ev else None)

        # Valuation score: blend of percentile ranks (lower multiple = better score)
        ev_pct = pct_rank(subj_ev, ev_ebs)
        pe_pct = pct_rank(subj_pe, pes)
        pb_pct = pct_rank(subj_pb, pbs)

        available = [x for x in [ev_pct, pe_pct, pb_pct] if x is not None]
        val_score = float(np.mean(available)) if available else 50.0

        # Growth-adjust: if subject has higher growth, premium is justified
        subj_growth = subject.get("revenue_growth_pct", 0)
        peer_growth  = np.mean([p.get("revenue_growth_pct",0) for p in peers]) if peers else 0
        if subj_growth > peer_growth + 5 and premium and premium > 0:
            val_score = min(100, val_score + 10)  # growth premium is justified

        verdict = ("CHEAP" if val_score >= 70 else "FAIR" if val_score >= 40 else "EXPENSIVE")

        return CompsResult(
            ticker=ticker, sector=sector,
            ev_ebitda=subj_ev, pe_forward=subj_pe, pb_ratio=subj_pb,
            ev_sales=subject.get("ev_sales"), fcf_yield_pct=subject.get("fcf_yield_pct"),
            ev_ebitda_pct=ev_pct, pe_pct=pe_pct, pb_pct=pb_pct,
            peer_median_ev_ebitda=round(med_ev,1) if med_ev else None,
            peer_median_pe=round(med_pe,1) if med_pe else None,
            premium_to_peer_pct=round(premium,1) if premium else None,
            valuation_score=round(val_score,1), verdict=verdict,
            peer_data=peers,
            narrative=(f"{ticker} trades at {subj_ev:.1f}x EV/EBITDA vs peer median {med_ev:.1f}x "
                       f"({premium:+.0f}% premium). " if subj_ev and med_ev else "") +
                      f"Valuation: {verdict} (score {val_score:.0f}/100).",
        )
