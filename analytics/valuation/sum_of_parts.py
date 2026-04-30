"""analytics/valuation/sum_of_parts.py — SOTP for diversified conglomerates."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional
from utils.logger import get_logger

log = get_logger(__name__)

@dataclass
class SOTPSegment:
    name: str
    metric: str          # EBITDA | Revenue | PAT | BV | Units
    value: float
    multiple: float
    multiple_basis: str  # EV/EBITDA | P/E | P/BV | EV/Sales
    ev_cr: float = 0.0
    rationale: str = ""

@dataclass
class SOTPResult:
    ticker: str
    segments: List[SOTPSegment] = field(default_factory=list)
    total_ev_cr: float = 0.0
    net_debt_cr: float = 0.0
    equity_value_cr: float = 0.0
    shares_cr: float = 1.0
    intrinsic_value_per_share: float = 0.0
    current_price: Optional[float] = None
    upside_pct: Optional[float] = None
    narrative: str = ""

class SumOfParts:
    def calculate(self, ticker: str, segments: List[dict],
                   net_debt_cr: float = 0.0, shares_cr: float = 1.0,
                   current_price: Optional[float] = None) -> SOTPResult:
        sotp_segments = []
        total_ev = 0.0
        for s in segments:
            ev = s["value"] * s["multiple"]
            total_ev += ev
            sotp_segments.append(SOTPSegment(
                name=s["name"], metric=s["metric"], value=s["value"],
                multiple=s["multiple"], multiple_basis=s.get("basis","EV/EBITDA"),
                ev_cr=round(ev,1), rationale=s.get("rationale","")))
        eq_val = total_ev - net_debt_cr
        iv = eq_val / shares_cr if shares_cr > 0 else 0
        upside = ((iv - current_price) / current_price * 100) if current_price else None
        return SOTPResult(
            ticker=ticker, segments=sotp_segments, total_ev_cr=round(total_ev,1),
            net_debt_cr=net_debt_cr, equity_value_cr=round(eq_val,1),
            shares_cr=shares_cr, intrinsic_value_per_share=round(iv,2),
            current_price=current_price, upside_pct=round(upside,1) if upside else None,
            narrative=(f"SOTP for {ticker}: {len(segments)} segments, total EV ₹{total_ev:.0f}Cr. "
                       f"Equity value ₹{eq_val:.0f}Cr = ₹{iv:.0f}/share. "
                       + (f"Upside: {upside:+.1f}%." if upside else "")))
